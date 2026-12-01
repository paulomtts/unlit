# 03.0.3.2 scenario: seam recordings of the steps — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Record, once and against the pinned `am` (`74cc2a0`), what each of `am`'s steps returns for a repository, board or plan folder built in a known state and what that state holds afterwards, as the committed seam recording `tests/scenario/recordings/seams/steps.json`, with one case per pin test of `tests/steps/` (but `test_reducers.py`).

**Architecture:** A steps driver (`tests/scenario/seams/steps_driver.py`, run with the pin's interpreter, the card's one importer of `agent_manager` besides the launcher driver) reads plain-data cases (`{"do": [action, ...], "observe": {...}}`), builds each case's state with setup actions, calls the steps' public functions, observes the result with plain `git`/`brd`/file reads, and prints plain data. The cases and their checks live recorder-side (`steps_cases.py` gathering one `steps_cases_<group>.py` per group, written with the builders of `steps_builders.py`); `steps` is registered in `seam_recorder.SEAMS`, so the existing seam record command records it twice, masked, and writes it only when both passes pass and match.

**Tech Stack:** Python 3.13, pytest, ruff, xarch; `git`, `brd` and `uv` on `PATH` for recording only; the pin checkout at `/home/mtts/Code/agent-manager-pin`.

**Spec:** `docs/superpowers/specs/03-0-3-2-scenario-seam-7344a065.md` (prepended in full below, under "The spec").

**How this plan was made:** every piece of code below was run before it was written here. The driver, the builders, the evaluator and all seven groups' cases were run against the real pin at `74cc2a0` through the recorder's own `run_driver` and `seam_environment`, each group twice, checked raw and masked, compared masked between the two passes, and scanned for raw varying values; every group came out `passes identical`, `0 failures`. The patches were cut from a git copy of `tests/scenario` at `594a5c3` with each task applied in order, so each `git apply` below applies to the state the task before it leaves. If a patch does not apply, stop and report it (do not hand-merge).

## The spec (prepended verbatim)

The whole spec follows, unchanged, between the two rules. Where this plan departs from it, the departure is listed in
"Where the plan departs from the spec" right after it, with the reason.

---

# 03.0.3.2 scenario: seam recordings of the steps (spec)

Card `7344a065`, milestone 0 (Pin `am`) of phase 03. Built on `594a5c3`, after card `21630702` (the launcher seam).
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Previous spec: `docs/superpowers/specs/03-0-3-1-scenario-seam-21630702.md`, cited as *launcher spec* by section (B1..B8).
Reference source, read only: `/home/mtts/Code/agent-manager-pin` at `74cc2a0`, cited as *pin*. The steps are
`src/agent_manager/steps/{worktree,verify,plan_check,docs_commit,integrate,rollup}.py`; their tests are
`tests/steps/test_*.py` (*pin tests*, cited as `<file>:<line>`). `test_reducers.py` is pure, belongs to milestone 1,
and is not touched here.

## Intent

Milestone 4 rebuilds `am`'s steps on real git and the real board, and the full recordings reach it only in milestone 5
(design l. 174, l. 193-199). This card records, once and against the real pin, what each step returns for a repository
(or board, or plan folder) built in a known state, and what that repository holds afterwards, so milestone 4 can replay
it:

1. **A steps driver** `tests/scenario/seams/steps_driver.py`, run with the pin's own interpreter. It builds each case's
   repository from plain-data setup actions, calls the steps' PUBLIC functions with plain data, observes the
   repository (branches, commits by message, merge parents, other refs, worktrees, files, board statuses) and prints
   plain data. It is the card's one exception to "nothing imports `agent_manager`". No test imports it.
2. **The steps cases** `STEPS_CASES` and their checks `steps_failures`, one case per pin test (or per parametrize row),
   each check a plain-data rendering of what that pin test asserts.
3. **`steps` registered** in `seam_recorder.SEAMS`, so the existing seam record command records
   `tests/scenario/recordings/seams/steps.json`, twice, masked, written only when both passes are identical.
4. **`tests/scenario/NOT_RECORDED.md`** gains one `## steps: <pin test>` entry per pin test the driver cannot
   reproduce from outside, with the reason.

`uv run pytest tests/scenario -q` still passes with no `am`, no `UNLIT_PIN_AM`, no `git` or `brd` needed by a test, and
no skips.

## Inherited constraints

| Constraint | Source |
|---|---|
| Milestone 0 records `am` at the steps seam: given a repository in a known state, what the step returns and what the repository looks like after. Milestone 4 replays it | design l. 170, l. 174, l. 193-199 |
| A seam that cannot be driven from outside `am` without reaching its private parts is listed and skipped, not forced | design l. 198-199; card |
| Values that vary between runs are replaced by stable placeholders; the same recording made twice must be identical | design l. 221-224 |
| Masks are named and narrow; a new varying value gets a new named mask, an existing one is never widened | design l. 267; launcher spec B5 |
| A recording is made only if it passes against `am`; otherwise it is listed with the reason | design l. 228-229; card |
| Recordings are committed; after milestone 0 they change only by a pull request that says why | design l. 230-231 |
| Recording uses temporary data folders, never the maintainer's real `am` data, board or this repository's git | design l. 232-233; card |
| Board changes are expressed as board state (statuses), not as `brd` command lines | design l. 235-237 |
| The driver may import `agent_manager`, call only PUBLIC names of this seam, take plain data, print plain data, live under `tests/scenario/seams/`, run as `uv run --project $UNLIT_PIN_AM python <script>`, and never be imported by a test. A case that needs a private name is listed in `NOT_RECORDED.md`, not forced | card |
| Cases come from the pin's `tests/steps/`, except `test_reducers.py` | card |
| Missing `UNLIT_PIN_AM` fails recording with a clear message, never a skip | card; launcher spec B3 |
| No engine code: nothing under `unlit/`; nothing but the drivers imports `agent_manager`; nothing imports `unlit` | design l. 170 ("No engine code"); card |
| Never edit the pin checkout, never `uv tool install`, never touch `~/.local` | card |
| Every `am` and `brd` call runs with `XDG_DATA_HOME` and every data folder inside the pass folder | card |
| Everything under `tests/scenario/`; recordings committed under `tests/scenario/recordings/` | card |
| `uv run xarch where tests/scenario/<file>` before creating a file. No `#` comments, contract-only docstrings, no `print` (use `sys.stdout.write`); never loosen the profile, a guard or a gate | card; `ruff.toml` |
| Scenario test code imports from `tests/scenario/` only (plus stdlib and `pytest`); no test imports a `_` name from another file | `xarch where tests/scenario/test_seam_recorder.py`; private-imports guard |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; also `uv run pytest tests/scenario -q` and the record command for what this card adds; the commit message says what was recorded | card |

`uv run xarch where` was run for the new files below: each is "support, scenario tier" (`test code: from
tests/scenario/ only`). The launcher spec verified that a driver under `seams/` importing `agent_manager` passes
`xarch check --strict` and `ruff check`; the steps driver imports more of `agent_manager` (`steps.*`, `locks`), which
the planner re-checks first. If that check fails, stop and report; do not hide the import.

## Files

| File | New? | Holds |
|---|---|---|
| `tests/scenario/seams/steps_driver.py` | new | the steps driver (B1). Imports only the standard library, `agent_manager.board` and `agent_manager.steps.{worktree,verify,plan_check,docs_commit,integrate,rollup}`. No `__init__.py` in `seams/` |
| `tests/scenario/steps_cases.py` | new | `STEP_GROUPS`, `STEP_FUNCTIONS`, `ACTION_KINDS`, `CHECK_OPS`, `STEPS_CASES`, `steps_failures(value) -> list[str]` (B3, B4). If the case data makes it unwieldy, the planner may split the data into `steps_cases_<group>.py` modules (each `xarch where`-checked first) assembled by `steps_cases.py`; the evaluator stays in `steps_cases.py` |
| `tests/scenario/seam_recorder.py` | modified | `Seam` gains `timeout: float`; `SEAMS` gains `steps`; `run_driver` takes the seam's name and names it in its errors; `seam_environment` isolates git (B2) |
| `tests/scenario/masking.py` | modified | one new mask, `stale-stamp` (B5) |
| `tests/scenario/test_masking.py` | modified | its rows for the new mask, and `test_the_readme_lists_every_mask`'s list |
| `tests/scenario/test_recordings.py` | modified | only the docstring of `MASK_PLACEHOLDERS` (it meets no `stale-stamp` either) |
| `tests/scenario/test_seam_recorder.py` | modified | `seam_environment`'s git isolation, `run_driver`'s seam name, `Seam.timeout`, the steps cases' well-formedness and `steps_failures` on hand-built values (B6) |
| `tests/scenario/test_seam_recordings.py` | modified | the committed `steps.json`: its checks, placeholders, raw values, and its `NOT_RECORDED.md` entries (B6) |
| `tests/scenario/recordings/seams/steps.json` | new | written only by the seam record command |
| `tests/scenario/NOT_RECORDED.md` | modified | B7 |
| `tests/scenario/README.md` | modified | B8 |

`recording.py`, `seam_recording.py`, `sandbox.py`, `recorder.py`, `seams/launcher_driver.py`,
`recordings/one_card_run.json` and `recordings/seams/launcher.json` do not change. The launcher recording is recorded
again by the verification step and must come out byte-identical (B2 changes its environment, not its answers).

## Behaviour

### B1. The steps driver

Run as `uv run --project <pin> python <worktree>/tests/scenario/seams/steps_driver.py <request.json>`, with the working
directory and environment the recorder gives (B2). It has the launcher driver's shape (launcher spec B1): the request
is `{"work": <absolute folder>, "cases": [{"id", "call", "given"}, ...]}`; each case runs in `<work>/<id>/` (created),
in its own `try` (the driver resolves `work` first, so a case folder has no symlink in its path); stdout gets one JSON document `{"cases": [{"id", "call", "given", "returned", "raised", "observed"},
...]}` in request order, then exit 0; `given` is echoed as requested; a malformed request (not that shape, an unknown
`call`, an unknown action kind, an unknown function for the group, a `given` that is not `{"do": list, "observe":
object?}`) writes one line to stderr and exits 2 with nothing on stdout. The driver prints no pid and no wall-clock
time. It never signals a process.

**`call` is the case's group**, one of `worktree`, `stale_base`, `verify`, `plan_check`, `docs_commit`, `integrate`,
`rollup` (`STEP_GROUPS`). Case ids are `<group>.<name>` (unique across the seam; a valid folder name).

**`given = {"do": [action, ...], "observe": {...}}`.** The actions run in order. Each is an object with exactly one
key naming its kind (plus the options listed). A setup action that fails stops the case: the case's `raised` is
`{"type": "SetupError", "message": "<action index>: <what failed>"}` and `returned` is null; `steps_failures` always
fails such a case. Otherwise `raised` is null and `returned` is a list holding one entry per call (in `do` order,
calls inside `threads` and `holding` included): `{"returned": <value>}` or `{"raised": {"type", "message",
"attributes"}}`. `observed` is always an object (B1d), filled also when a call raised.

#### B1a. Tokens and special arguments

In every string of an action (values only, recursively), when that action runs:

| Token | Becomes |
|---|---|
| `<case>` | the case folder |
| `<python>` | the driver's `sys.executable` |
| `<card:NAME>` | the id of the board card made under `NAME` in this case (B1b `card`) |
| `<captured:NAME>` | the text a `capture` action stored under `NAME` |

An argument value that is an object with exactly one of these keys is built into a Python value: `{"$path": s}` a
`pathlib.Path`; `{"$tuple": [...]}` a tuple; `{"$bytes": s}` `s.encode()`; `{"$hex": s}` `bytes.fromhex(s)`;
`{"$iter": [...]}` a one-shot iterator over the list; `{"$object": {...}}` a `types.SimpleNamespace` with those
attributes (used for `card_details`); `{"$join": [s, ...]}` the strings concatenated (used to keep a literal
that a mask would replace out of the recorded `given`, B4 plan_check); `{"$returned": N}` the value the case's call number `N` (0-based) returned.
Anything else is passed as the plain JSON value (an object stays a `dict`, `null` is `None`).

**On output**, in every string and key of the case's answer (not `given`): the case folder (as given and as resolved,
longest first) becomes `<case>`; `sys.executable` becomes `<python>`; each known card id becomes `<card:NAME>`. A
returned tuple is written `{"$tuple": [...]}`, bytes `{"$hex": ...}`, a `Path` its string, a `verify.CommandResult`
`{"exit_code", "stdout", "stderr"}`. So checks read the same values raw and masked.

`raised` of a call: `type(error).__name__`, `str(error)`, and `attributes`: every entry of `vars(error)` whose name
does not start with `_` and whose value is plain data (str, int, float, bool, None, or a list or tuple of those),
converted as above. This carries `GitError.argv/exit_code/message`, `VerifyError.argv`,
`UntaggedDocumentsError.plan_hash/spec_path/plan_path`, `PartlyIgnoredDocumentsError.ignored/tracked`,
`MergeInProgressError.worktree`, `BoardError`'s fields.

#### B1b. Actions

Setup actions (each runs with `cwd` = the case folder; a non-zero git or brd exit is a setup failure unless said):

| Action | Does |
|---|---|
| `{"repo": P}` | `git init -q -b main P` (parents made), then writes `P/README.md` = `base\n`, adds and commits it with message `add README.md` |
| `{"bare": P}` | `git init -q --bare -b main P` |
| `{"git": [CWD, arg, ...], "expect_failure"?: true, "capture"?: NAME}` | `git -C CWD arg...`; with `expect_failure` it must exit non-zero (else setup failure); with `capture` its stdout is stored under `NAME`, trailing newlines removed (leading space kept), or, with `"raw": true` on the action, unchanged |
| `{"capture": {"name": N, "git": [CWD, arg, ...]}}` | the same as `git` with `capture`, for readability (it takes `raw` too); captured values are also written to `observed.captured` |
| `{"commit": {"cwd", "file", "text", "message"?}}` | writes `cwd/file`, `git add -- file`, `git commit -q -m <message or "add <file>">` |
| `{"write": {"path", "text"}}` / `{"write_bytes": {"path", "hex"}}` | writes the text (UTF-8, `newline=""`: byte-exact, no newline translation) or the bytes; parents made |
| `{"mkdir": P}`, `{"remove": P}`, `{"symlink": {"link", "target"}}`, `{"chmod": {"path", "mode"}}` | as named; `remove` deletes a file or a whole tree; `mode` is an int (`493` for `0o755`) |
| `{"env": {NAME: str or null}}` | sets (or, for null, unsets) `os.environ[NAME]` for the rest of the case; the driver restores the whole environment when the case ends |
| `{"path_prepend": P}` | puts `P` in front of `os.environ["PATH"]` for the rest of the case |
| `{"board": P}` | `brd init --name seam-board` in `P` (made); `P` is this case's board folder for `card` and `brd` |
| `{"card": {"name", "title", "parent"?: NAME, "blocked_by"?: [NAME]}}` | `brd add --title T [--parent <id>]` in the board folder, remembers its id under `name`, then `brd block <id> --by <id>` per blocker |
| `{"brd": [arg, ...]}` | `brd arg...` in the board folder (`<card:NAME>` expanded), for example `update <card:S> --status in_progress` |
| `{"snapshot": {"name", "path"}}` | stores the sorted list of every path under `path` (relative, folders with a trailing `/`) in `observed.snapshots[name]`; `<data>` in `path` is `XDG_DATA_HOME` |

Call actions:

| Action | Does |
|---|---|
| `{"call": FUNCTION, "args": {...}, "runner"?: RUNNER, "env"?: {...}}` | calls the public function `FUNCTION` (keyword arguments from `args`, built as B1a; a runner built from `RUNNER` is passed as the function's runner parameter: `git_runner` for worktree, docs_commit and integrate functions, `runner` for `run_suite`, `read` for `find_validated_plan`). `env` sets those variables only for the call |
| `{"threads": [[call, ...], ...], "order"?: "sorted"}` | runs each list in its own thread; all start behind one barrier; joined with a 120 s limit. Results are appended in list order; with `"order": "sorted"` they are appended sorted by their JSON text (used where which thread wins is not deterministic but the set of answers is) |
| `{"holding": {"lock": "git" or "board", "path", "do": [call, ...], "same_thread"?: true, "wait"?: 10}}` | takes `worktree.git_lock(path)` or `board.write_lock(path)` (public) in the driver's thread, runs `do` in a new thread (or, with `same_thread`, in the holding thread), joins it for `wait` seconds, then releases. `observed.finished` gains one bool per `holding` (did the calls finish while the lock was held); results of calls that finished later are appended once they finish |

`FUNCTION` is one of (`STEP_FUNCTIONS`, by group; `stale_base` may use `worktree.*` and `docs_commit.*`):

| Group | Functions |
|---|---|
| worktree | `ensure`, `run_git`, `fast_forward_base`, `worktree_paths`, `branch_exists` |
| verify | `run_suite`, `run_command`, `last_line`, `plain_text`, `command_diagnostic`, `exit_label` |
| plan_check | `find_validated_plan`, `has_validated_plan`, `mark_validated`, `matches_card`, `pick_plan` |
| docs_commit | `commit_documents`, `plan_hash`, `with_trailer` |
| integrate | `merge_tip`, `measure_merge`, `merge_completed_gate` |
| rollup | `set_status`, `stored_status`, `rollup_status` |

#### B1c. Runners (plain data the driver turns into a callable)

**Git runner** (`git_runner=`): `{"inner": "git" | "empty", "record"?: bool, "answers"?: [...], "overlap"?: {...},
"barrier"?: {...}}`. For each argv: the first answer whose `when` tokens all occur in the argv decides (an empty
`when` matches every argv): `{"when", "stdout": s}` returns `s`; `{"when", "error": {"message", "exit_code"}}` raises
`worktree.GitError(message, argv=argv, exit_code=exit_code)`; `{"when", "before": [setup action, ...]}` runs those
actions, then falls through to `inner`. With no answer, `inner` decides: `"git"` is `worktree.run_git`, `"empty"`
returns `""`. With `record`, every argv received is appended to `observed.git_calls[k]` (`k` = the call's index in
`returned`, as a string; for calls of a `"order": "sorted"` thread block, the index after sorting, so the keys do
not depend on which thread won) and, once the actions are done, `observed.all_git_calls` holds the same argvs as one
flat list in call-index order (the path for a check over several calls). `overlap: {"when", "seconds", "name"}` sleeps `seconds` inside every matching argv and keeps
the highest number of matching argvs in flight at once, across every runner of the case with that `name`, in
`observed.overlap_peak[name]`. `barrier: {"when", "name", "parties"}`: after a matching argv returns, waits on the
case's barrier `name` (30 s) once per call.

**Command runner** (`runner=` of `run_suite`): `{"inner": "run_command" | "none", "params": "two" | "env",
"record"?: bool, "answers"?: [...]}`. `params: "two"` builds `def runner(argv, cwd)` (a strict two-parameter
runner), `"env"` builds `def runner(argv, cwd, env=None)`. Answers: `{"when", "exit_code", "stdout", "stderr"}`
returns that `CommandResult`; `{"when", "raise": "FileNotFoundError" | "PermissionError" | "NotADirectoryError"}`
raises `FileNotFoundError(2, "No such file or directory", argv[0])`, `PermissionError(13, "Permission denied",
argv[0])`, `NotADirectoryError(20, "Not a directory", argv[0])`. No answer: `"run_command"` calls
`verify.run_command`, `"none"` is a setup failure. With `record`, each call appends `{"argv", "cwd", "env"}` to
`observed.command_calls[k]`, where `env` is `"absent"` when the runner was called with two arguments, else the
overlay.

**Read runner** (`read=` of `find_validated_plan`): `{"inner": "read_file", "answers": [{"when_suffix": s, "raise":
{"type": "PermissionError", "errno": 13, "message": m}}]}`: a path ending in `s` raises `PermissionError(errno, m)`;
other paths are read by `plan_check.read_file`.

#### B1d. Observations (`given.observe`, read after the last action)

| Key in `observe` | Gives in `observed` |
|---|---|
| `repos: [P]` | `repos[P]`: `branches` {short name: commits newest first, `git log --topo-order`, each `{"sha", "message" (full, trailing newline stripped), "parents": [parent subjects], "files": [paths changed against the first parent, sorted], "author": "%an <%ae> %ad" with `--date=raw`, "committer": same for the committer, "signed": bool (the raw object has a `gpgsig` header)}`}; `refs`, a list sorted by name of `{"name": <full ref name>, "subject", "sha", "named_by_sha": bool (the name holds `/<first 8 of sha>-`, computed before masking)}` for every ref outside `refs/heads/` (remotes, `refs/am/stale/...`, tags); `head`: the branch name, or `detached` |
| `trees: [W]` | `trees[W]`: `branch` (name or null), `head` (subject or null), `sha` (HEAD sha or null), `status` (the unchanged stdout of `git status --porcelain --untracked-files=all`; compare it only with a `raw` capture of the same command or with `measure_merge`'s `status`), `merge_head` (subject of `MERGE_HEAD`, or null) |
| `worktrees: [P]` | `worktrees[P]`: git's registered worktrees of repo `P`, sorted by path, each `{"path", "branch", "detached", "exists", "prunable"}` |
| `reflogs: [[P, ref]]` | `reflogs["P ref"]`: `[{"sha", "message"}]` newest first |
| `files: [F]` | `files[F]`: the text (UTF-8), `{"hex": ...}` when it is not UTF-8, or null when absent |
| `digests: [F]` | `digests[F]`: `{"length": chars, "sha256": hex}` of the text after B1a's output substitutions (so a log header naming the interpreter or the case folder digests the same on every machine and pass), for logs too long to record |
| `exists: [F]` | `exists[F]`: bool |
| `dirs: [D]` | `dirs[D]`: sorted names in `D`, or null |
| `find: [{"root", "pattern"}]` | `find["root pattern"]`: sorted relative paths under `root` matching the glob (`**/*.lock`) |
| `environ: [NAME]` | `environ[NAME]`: the driver's value after the calls, or null |
| `board: true` | `board` {card name: status} of every card made in the case |
| `locks_free: [{"lock", "path"}]` | `locks_free["lock path"]`: whether a fresh thread can `acquire(timeout=5)` and release `worktree.git_lock(path)` / `board.write_lock(path)` |

Plus, whenever used: `git_calls`, `all_git_calls`, `command_calls`, `overlap_peak`, `captured`, `snapshots`, `finished`.

All repository reads use plain `git` commands run by the driver after the calls; nothing reads `am`'s private state.

### B2. Recording the steps seam

`SEAMS` gains `steps`, after `launcher`: `Seam(Path(...)/"seams"/"steps_driver.py", STEPS_CASES, steps_failures,
timeout=STEPS_TIMEOUT)` with `STEPS_TIMEOUT = 1200`; the launcher keeps `DRIVER_TIMEOUT` (300). `record_seam`,
`main` and the record command are unchanged otherwise (launcher spec B3): `UNLIT_PIN_AM=... uv run python -m
tests.scenario.seam_recorder steps` records only the steps; no names records both.

`run_driver(name, command, request, cwd, env, timeout)`: the error texts name the seam: `the <name> driver did not
finish within <t> seconds`, `the <name> driver exited <n>: ...`, `the <name> driver printed no cases: ...`, `the
<name> driver answered for ...`.

`seam_environment(environ, folder)` additionally, for every seam (the launcher uses no git, so its answers do not
change): drops every variable starting `GIT_`; writes `<folder>/gitconfig` with `sandbox.write_git_config` (the
identity `scenario tests <scenario@example.com>`, `commit.gpgsign = false`); sets `GIT_CONFIG_GLOBAL` to it,
`GIT_CONFIG_NOSYSTEM=1`, and `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE` to `SEAM_GIT_DATE = "2026-01-01T00:00:00
+0000"`. Fixed dates make every commit, and so every sha and short sha, the same in both passes; an explicit
`--date` or `--author` in a setup action still wins for the author. `PATH` passes through (`git`, `brd` and `uv` must
be on it; `brd` keeps its data under `XDG_DATA_HOME`, inside the folder, and so do `am`'s lock files).

### B3. The steps cases

`STEPS_CASES` is a list of `{"id", "call", "given", "expect", "checks"}`, in the order of B4's tables (groups in the
order `worktree`, `stale_base`, `verify`, `plan_check`, `docs_commit`, `integrate`, `rollup`; rows in pin line order).
`expect` and `checks` are recorder-side only (not sent, not recorded). `expect` is a list with one `"returned"` or
`"raised:<Type>"` per entry of `returned`. A check is `{"path": [key or index, ...], "op": OP, ...}`, read from the
answer `{"returned": [...], "observed": {...}}`. `CHECK_OPS`:

| op | Passes when the value at `path` ... |
|---|---|
| `equals` / `differs` (`value`) | equals / does not equal `value` |
| `same_as` / `differs_from` (`other`: a path) | equals / does not equal the value at `other` |
| `contains` / `lacks` (`value`) | (a string) holds / does not hold the substring; (a list) holds / does not hold the element |
| `starts_with` / `ends_with` (`value`) | is a string starting / ending with `value`, or a list whose first / last items equal the list `value` |
| `matches` (`value`: a regex) | is a string the regex matches in full |
| `length` (`value`) | is a list, object or string of that length |
| `keys` (`value`) | is an object whose sorted keys are `value` |
| `count_containing` (`value`: list, `count`) | is a list with exactly `count` elements (each a list or string) containing every item of `value` |
| `each_lacks` (`value`: list) | is a list none of whose elements contains any item of `value` |
| `has_item` (`where`: {field: value} or `where_same`: {field: path}) | is a list holding an object whose fields match |
| `in_order` (`value`: list of strings) | is a string in which those substrings occur in that order |
| `absent` | does not exist (a missing key) |

A check never compares a raw sha, a raw path outside `<case>` or a wall-clock time with a literal (the fixed author
and committer lines a case sets itself, in git's `<epoch> <zone>` form, may be literals): it uses `same_as` against a
`captured` value or another observed value, so it reads the same raw and masked. The planner may add an op when a row
needs one, with its own test row.

`steps_failures(value) -> list[str]` checks a `{"cases": [...]}` value (raw, or masked as committed), one line per
failure, each starting `<id>: `: the ids are `STEPS_CASES`' in order (else one line naming the first difference, as
`launcher_failures`); a case-level `raised` (setup failure) fails; each entry of `returned` matches its `expect`
(`<id>: call <k>: expected returned, got raised GitError: ...` and the reverse, and a wrong type); the number of
entries equals `len(expect)`; each check passes (`<id>: check <n> (<op> at <path>): got <value>`).

### B4. Case tables

Each row is one case (`id` = `<group>.<name>`), carrying one pin test (or one parametrize row). Lines and literal
strings come from the pin test named; the planner writes `given` from it with the actions of B1b, keeping every
value the pin test uses (branch names, file names and texts, messages, commands), and writes one check per pin
assertion listed. "obs" lists what `observe` must hold for the checks. Where a row says **in part**, the half that
cannot be driven from outside is listed in `NOT_RECORDED.md` under `## steps, in part: <pin test>` (B7).

#### worktree (`test_worktree.py`)

Shorthand: `R` = `<case>/repo` (a `repo` action), `W` = `<case>/wt`. `E(...)` = `ensure(branch="m1/task-9",
base="main", worktree=W, repo_dir=R)` with the named arguments changed. `REC` = git runner `{"inner": "git",
"record": true}`. `RMRF(branch)` = `E(branch)`, `commit` `prior.txt` = `work from before the rm -rf\n` in `W`,
`capture prior` = `rev-parse HEAD` in `W`, `remove W` (the pin's `_rm_rf_after_a_commit`; its `ensure` is a call
and has its own `expect`). FORBIDDEN = each git call lacks `reset`, `clean`, `commit`, `push`, `prune`; no call
contains both `checkout` and `-f`, or both `worktree` and `remove`.

| pin | name | do | expect | checks (obs) |
|---|---|---|---|---|
| 102 | `worktree_paths_takes_only_the_worktree_lines` | `worktree_paths(porcelain=<the test's text>)` | returned | equals the test's list |
| 115 | `worktree_paths_of_empty_output_is_empty` | `worktree_paths("")` | returned | equals `[]` |
| 119 | `branch_exists_matches_a_whole_line_never_a_prefix` | the test's `branch_exists` calls | returned each | each value as the test asserts |
| 126 | `branch_exists_ignores_blank_and_padded_lines` | as the test | returned each | as the test |
| 133 | `run_git_returns_stdout` | R; `run_git(["-C", R, "rev-parse", "--abbrev-ref", "HEAD"])` | returned | equals `main\n` |
| 138 | `run_git_raises_git_error_carrying_argv_and_exit_code` | `run_git(["-C", "<case>", "rev-parse", "--verify", "origin/nope"])` | raised:GitError | `attributes.argv` equals the argv; `exit_code` differs from 0 and null |
| 146 | `a_missing_git_executable_becomes_a_git_error` | `mkdir <case>/no-git`; `run_git([...])` with call `env {"PATH": "<case>/no-git"}` (**adapted**: the pin monkeypatches `worktree.GIT`) | raised:GitError | `argv` as given; `exit_code` null; message contains `could not run git` |
| 190 | `bad_arguments_<pin id>` ×12 (`empty_branch`, `blank_branch`, `empty_base`, `blank_base`, `relative_worktree`, `empty_worktree`, `relative_repo_dir`, `empty_repo_dir`, `none_branch`, `none_base`, `none_worktree`, `non_path_repo_dir`) | `ensure` with the test's defaults (`/abs/wt`, `/abs/repo`) and that override; runner `{"inner": "empty", "record": true}` | raised:ValueError | message contains the field; `git_calls.0` length 0 |
| 204 | `a_fresh_branch_and_missing_worktree_is_created` | R; `E()` | returned | equals `{"branch": "m1/task-9", "worktree": "<case>/wt", "branch_existed": false, "worktree_existed": false, "created": true, "commit_count": 0}`; `trees.W.branch` = `m1/task-9` |
| 226 | `a_directory_that_is_not_a_registered_worktree_propagates_gits_failure` | R; `write W/stray.txt`; `E()` | raised:GitError | `argv` contains `worktree` and `add` |
| 248 | `an_exact_branch_match_is_required_before_checking_out` | R; `git R branch m1/task-9`; `E(branch="m1/task-")` | returned | `branch_existed` false, `created` true; `trees.W.branch` = `m1/task-` |
| 267 | `a_second_identical_call_is_a_no_op` | R; `E()`; `capture before` (HEAD of W); `E()` | returned ×2 | second: existed both true, `created` false; `trees.W.sha` same_as `captured.before` |
| 286 | `an_existing_worktree_add_is_never_attempted_a_second_time` | R; `E()`; `E(runner=REC)` | returned ×2 | `git_calls.1` each_lacks `add` |
| 304 | `uncommitted_local_changes_survive_untouched` | R; `E()`; write `W/README.md`, `W/scratch.txt` (the test's texts); `capture status` (`status --porcelain --untracked-files=all` in W, `raw`); `E()` | returned ×2 | both files' texts; `trees.W.status` same_as `captured.status` |
| 324 | `a_non_normalized_worktree_path_still_counts_as_existing` | R; `E()`; `E(worktree="<case>/wt/./")` | returned ×2 | second: `worktree_existed` true, `created` false |
| 349 | `a_sibling_worktree_at_another_path_does_not_count_as_this_one` | R; `git R worktree add <case>/sibling-wt -b m1/task-8`; `E()` | returned | `worktree_existed` false, `created` true; `exists` sibling true |
| 368 | `an_existing_branchs_commits_survive_the_checkout_path` | R; staging worktree on `m1/task-9`; commit `prior.txt`; `capture prior`; `git R worktree remove` it; `E()` | returned | `branch_existed` true, `created` true, `commit_count` 1; `trees.W.sha` same_as `captured.prior`; `files` `W/prior.txt` |
| 395 | `commit_count_counts_only_the_commits_on_top_of_the_base` | R; `E()`; commit `one.txt`, `two.txt` in W; `E()` | returned ×2 | second: existed true, created false, count 2 |
| 416 | `an_unparseable_commit_count_is_zero_rather_than_a_crash` | R; `E(runner={"inner": "git", "answers": [{"when": ["rev-list"], "stdout": "\n"}]})` | returned | count 0, created true |
| 440 | `a_non_numeric_commit_count_is_zero_rather_than_a_crash` | as 416 with `stdout` `fatal: bad revision\n` | returned | count 0 |
| 477 | `a_base_with_no_origin_falls_back_to_the_local_ref` | R; `capture local` (`rev-parse HEAD` in R); `E()` | returned | created; `trees.W.sha` same_as `captured.local` |
| 496 | `origin_is_preferred_over_the_local_ref_when_it_resolves` | R; `bare <case>/origin.git`; remote add, push, fetch (the fixture); `capture origin` (`rev-parse origin/main`); commit `local-only.txt` in R; `E()` | returned | created; `trees.W.sha` same_as `captured.origin`; `files` `W/local-only.txt` null |
| 517 | `the_origin_probe_is_recorded_and_its_failure_is_not_an_error` | R; `E(runner=REC)` | returned | `git_calls.0.2` ends_with `["rev-parse", "--verify", "--quiet", "origin/main"]` (the pin's `calls[2][2:]`); created |
| 546 | `no_forbidden_git_operation_runs_on_any_path` | the test's three calls, all with REC | returned ×3 | created, branch_existed, created false; FORBIDDEN on `all_git_calls`; `files` `<case>/wt-8/prior.txt`; `count_containing ["worktree","add"]` = 2 on `all_git_calls`; each_lacks `-f`, `--force` there |
| 631 | `eight_distinct_lanes_in_parallel_all_succeed` | R; `threads`: 8 lists of one `ensure(branch="m4/lane-i", worktree="<case>/wt-i")` with runner `{"inner": "git", "overlap": {"when": ["worktree", "add"], "seconds": 0.05, "name": "add"}}`; `capture main` | returned ×8 | all created; `overlap_peak.add` = 1; `worktrees.R` length 9; each `trees.wt-i.branch` = `m4/lane-i`, `sha` same_as `captured.main`; `find R/.git **/*.lock` = `[]` |
| 685 | `two_threads_ensuring_the_same_worktree_both_succeed` | R; `threads` (`order: sorted`) of two `ensure(branch="m4/same")` with runner `{"inner": "git", "barrier": {"when": ["--verify"], "name": "after_reads", "parties": 2}}` | returned ×2 | sorted `created` false, true; the false one has `worktree_existed` true; exactly one `worktrees.R` entry at W; `trees.W.branch` `m4/same` |
| 747 | `a_failed_add_releases_the_repository_lock` | R; `write <case>/stray/stray.txt`; `ensure(m4/stray, <case>/stray)`; `ensure(m4/after, <case>/wt-after)` | raised:GitError, returned | `locks_free` git R true (read after both; the second call proves it too); second created |
| 771 | `a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock` | R; `ensure(m4/shared, wt-one)`; `ensure(m4/shared, wt-two)` | returned, raised:GitError | `argv` contains `add`; `locks_free` git R true |
| 794 | `a_different_repository_is_never_blocked_by_this_ones_lock` | R; `repo <case>/other-repo`; `holding` git lock of R: `ensure(m4/other, wt-other, repo_dir=other)` | returned | `finished.0` true; created. **in part**: holds the public `git_lock` (both layers) instead of the private `_repo_lock` |
| 813 | `an_existing_worktree_takes_no_lock` | R; `ensure(m4/resume, wt-resume)`; `holding` git lock of R: the same call | returned ×2 | `finished.0` true; second created false. **in part** as 794 |
| 947 | `a_cleanly_removed_worktree_and_branch_take_the_plain_add` | R; `E()`; `git R worktree remove W`; `git R branch -D m1/task-9`; `E(runner=REC)` | returned ×2 | second: F, F, T; the only add argv equals `["-C", "<case>/repo", "worktree", "add", "<case>/wt", "-b", "m1/task-9", "main"]`; each_lacks `-f`, `--force`; `exists` W |
| 991 | `an_rm_rf_worktree_whose_branch_survives_is_re_added_with_its_commits` | R; `RMRF("m1/task-9")`; `E(runner=REC)`; `E(runner=REC)` | returned ×3 | second equals the pin's dict; `trees.W.sha` same_as `captured.prior`; branch log has `add prior.txt`; `files` prior; the only add argv equals `[... "add", "-f", W, "m1/task-9"]`; no `worktrees.R` entry prunable; FORBIDDEN; third: existed, not created, no add |
| 1034 | `an_rm_rf_worktree_whose_branch_is_also_gone_is_re_cut_from_base` | R; `RMRF("m1/task-9")`; `git R branch -D m1/task-9` with `expect_failure`; `git R update-ref -d refs/heads/m1/task-9`; `E(runner=REC)` | returned ×2 | second equals the pin's dict; the add argv `[... "add", "-f", W, "-b", "m1/task-9", "main"]`; W's sha same_as R's HEAD (`capture`); `files` prior null; branch; none prunable; FORBIDDEN |
| 1076 | `two_threads_recovering_the_same_rm_rf_worktree_both_succeed` | R; `RMRF("m4/same")`; `threads` (`sorted`) of two `ensure(m4/same, W)` with runner `{"inner": "git", "record": true, "barrier": {"when": ["--verify"], "name": "after_reads", "parties": 2}}` | returned ×3 | sorted created false, true; loser existed; in `all_git_calls` (only the two threaded calls record) exactly one add, equal to `[... "add", "-f", W, "m4/same"]`; W sha same_as prior; one entry at W |
| 1127 | `a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock` | R; `RMRF("m4/occupied")`; `write W` = `someone else's file\n`; `ensure(m4/occupied, W)` | returned, raised:GitError | `argv` contains `add` and `-f`; `files` W unchanged; `locks_free` git R |
| 1151 | `recovering_a_stale_worktree_leaves_every_other_worktree_registered` | R; sibling worktree `m1/task-8`; `other-stale-wt` on `m1/task-7`, then `remove` it; `RMRF("m1/task-9")`; `E(runner=REC)` | returned ×2 | created; `worktrees.R` holds sibling (exists), other-stale (not exists), W (exists); FORBIDDEN |
| 1186 | `a_stale_path_never_forces_a_branch_already_live_at_another_path` | R; `RMRF("m1/other")`; `git R worktree add <case>/live-wt -b m1/task-9`; `E(runner=REC)` | returned, raised:GitError | `argv` contains `add`; each_lacks `-f`, `--force`; `exists` W false; one `worktrees.R` entry on branch `m1/task-9`; `locks_free` git R |

Not recorded (B7): 589, 602, 611, 834, 846 (the private `_repo_lock`, or lock-object identity and the private
`_local`), 857 (another process holding the lock, observed through the monkeypatched `locks._backoff`), 915 (the
monkeypatched `_timeout`).

#### stale_base (`test_stale_base.py`)

Shorthand: CLONE = the `clone` fixture built with actions: `bare <case>/origin.git`; `mkdir <case>/seed`, `git
<case>/seed init -q -b main`; commit `a` (text `a`, message `a`); remote add origin, push; `git <case> clone -q
<case>/origin.git <case>/local`; commit `upstream-only` in seed, push; `git <case>/local fetch -q origin`. `L` =
`<case>/local`. `ensure` arguments are passed as the test does (`{"$path": ...}` for `wt` and `local`).

| pin | name | do | expect | checks (obs) |
|---|---|---|---|---|
| 57 | `a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches` | CLONE; `capture upstream` (`rev-parse origin/main` in L); `ensure("task-1", "main", W, L, fast_forward=true)` | returned | `base_fast_forwarded` true; `commit_count` 0; L's `main` tip sha and `trees.W.sha` same_as `captured.upstream` |
| 72 | `a_base_that_is_not_checked_out_is_moved_by_update_ref` | CLONE; `git L switch -q -c other`; capture upstream; ensure as 57 | returned | `main` tip same_as upstream |
| 83 | `a_base_with_local_only_commits_is_never_touched` | CLONE; commit `local-only` in L; `capture mine`; ensure as 57 | returned | `base_fast_forwarded` absent; `main` tip same_as mine |
| 94 | `a_dirty_checked_out_base_is_left_alone` | CLONE; `capture before`; `write L/a` = `edited`; ensure as 57 | returned | key absent; `main` same_as before; `files` `L/a` = `edited` |
| 107 | `without_the_flag_the_base_never_moves` | CLONE; `capture before`; `ensure("task-1", "main", W, L)` | returned | `main` tip same_as before |
| 139 | `a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` | the test's `repo` built by actions; `commit_documents` as the test (`card_details={"$object": {"title": "T"}}`) | returned | `preserved_ref` starts with `refs/am/stale/task-1/`; `repos.R.refs` `has_item` with `where_same` `name` = `returned.<k>.returned.preserved_ref` and `sha` = the captured old tip, and `where` `named_by_sha` true (the pin's `<old tip[:8]>` prefix); `task-1`'s second commit is main's tip (same sha); `files` `old-work` null; head message ends `Plan-Hash: <the test's digest>`. **in part**: `reducers.stale_branch_gate` is milestone 1's |
| 155 | `a_branch_with_some_commits_of_this_plan_resumes_untouched` | as the test | returned | `preserved_ref` absent; both files present; `task-1` has the `my-work` commit |
| 170 | `a_dirty_worktree_keeps_a_stale_branch_as_it_is` | as the test (plus `scratch.txt`) | returned | `preserved_ref` absent; `old-work` present; `task-1` has the captured old tip; `repos.R.refs` equals `[]` (no `refs/am/stale/` ref) |
| 184 | `a_stale_branch_is_recreated_on_the_fetched_base` | CLONE-shaped, then as the test | returned | `preserved_ref` present; `task-1`'s second commit is `origin/main`'s tip (`upstream-only`). **in part** as 139 |

#### verify (`test_verify.py`)

Shorthand: `py(S)` = the command string `<python> -c <shlex-quoted S>` (the test's `_py`); `RS(...)` =
`run_suite(commands=..., worktree=...)` with the named arguments; `C` = `<case>`; `R0` = command runner `{"inner":
"none", "params": "two", "record": true, "answers": [{"when": [], "exit_code": 0, "stdout": "fine\n", "stderr":
""}]}`; `RE` = `R0` with `params: "env"`; `Rx(c, out, err)` = `{"inner": "none", "params": "two", "answers":
[{"when": [], "exit_code": c, "stdout": out, "stderr": err}]}`; `L` = `<case>/logs` (`mkdir`); `wt` = `<case>/wt`
(`mkdir`). PROBE = the test's id-probe script.

| pin | name | do | expect | checks (obs) |
|---|---|---|---|---|
| 59 | `last_line_is_the_last_non_empty_trimmed_line` | `last_line(<the test's text>)` | returned | `42 passed` |
| 65 | `last_line_is_empty_for_empty_whitespace_and_none` | 3 calls: `""`, `"   \n\t\n"`, null | returned ×3 | each `""` |
| 71 | `last_line_drops_the_carriage_return_of_crlf_output` | `last_line("first\r\nsecond\r\n")` | returned | `second` |
| 75 | `plain_text_strips_ansi_sequences_and_control_characters` | as the test | returned | `red fail` |
| 79 | `plain_text_truncates_past_the_cap_with_one_ellipsis` | the test's 3 calls | returned ×3 | as the test |
| 85 | `plain_text_is_the_empty_string_for_none` | `plain_text(null)` | returned | `""` |
| 89, 96, 107, 114 | `command_diagnostic_prefers_the_last_stderr_line`, `..._falls_back_to_stdout_when_stderr_is_blank`, `..._falls_back_to_the_bare_message_when_both_are_blank`, `..._never_returns_an_empty_string` | the test's calls | returned each | the test's values (`no output` for the last two) |
| 130 | `exit_label_formats_codes_verbatim_<code>` ×3 (1, 2, 300) | `exit_label(c)` | returned | `exit <c>` |
| 142 | `exit_label_names_the_signal_of_a_negative_code_<signal>` ×3 (-9, -15, -11) | `exit_label(c)` | returned | the test's label |
| 147 | `exit_label_falls_back_to_the_bare_number_for_an_unknown_signal` | `exit_label(-200)` | returned | `exit -200 (signal 200)` |
| 151 | `a_single_green_command_passes_with_its_last_stdout_line` | `RS([py(...)], C)` real | returned | passed, detail `""`, one row, tail `7 passed` |
| 159 | `every_green_command_runs_in_order` | as the test | returned | 3 rows in order |
| 169 | `commands_run_with_cwd_set_to_the_worktree` | `RS([py(print realpath(getcwd()))], wt)` | returned | tail equals `<case>/wt` (the case folder is resolved before use, so its realpath is itself) |
| 177 | `an_empty_command_list_passes_with_nothing_verified` | `RS([], C)` | returned | equals `{"passed": true, "verified": [], "detail": ""}` |
| 187 | `run_suite_leaves_the_worktree_and_the_repo_untouched` | R; `capture head`; `RS([py("print('green')")], R)` | returned | passed; `trees.R.status` `""`; sha same_as head |
| 212, 230, 244, 254, 261, 268, 289, 303 | `a_red_command_reports_its_stderr_line`, `..._with_a_stdout_only_diagnostic_reports_that_stdout_line`, `..._stops_the_commands_after_it` (the second command writes `<case>/second-ran.txt`; obs that file null), `a_silent_red_command_still_carries_a_tail_and_a_detail`, `undecodable_output_is_replaced_rather_than_crashing_the_step`, `a_huge_real_output_is_capped_at_three_hundred_characters`, `a_red_command_with_a_green_looking_last_line_names_its_exit_code`, `a_command_killed_by_a_signal_is_reported_as_that_signal` | the test's real commands | returned | the test's rows, tails and detail |
| 274, 315, 337, 346, 363, 383, 392 | `ansi_colour_and_over_long_lines_are_flattened_in_the_result`, `a_signal_style_code_from_the_runner_is_labelled_with_its_name`, `an_unknown_negative_code_falls_back_to_the_bare_number`, `the_exit_code_survives_over_long_and_ansi_stream_content`, `a_green_stdout_under_an_unrelated_stderr_line_still_leads_with_the_code`, `a_crlf_diagnostic_leaves_no_carriage_return_in_the_tail`, `an_out_of_range_positive_code_is_reported_verbatim` | `RS([<the test's command>], C, runner=Rx(<the test's values>))` | returned | the test's rows and detail |
| 401 | `a_red_argv_command_keeps_its_sequence_and_shows_its_joined_argv` | `RS([{"$tuple": ["fake", "suite"]}], C, Rx(1, "", ""))` | returned | row `command` equals `{"$tuple": ["fake", "suite"]}`; detail contains `fake suite` |
| 419 | `only_the_red_row_after_green_rows_gains_an_exit_code` | `RS(["one", "two", "red"], C, runner {"inner": "none", "params": "two", "answers": [{"when": ["red"], "exit_code": 1, "stdout": "1 failed\n", "stderr": ""}, {"when": [], ...fine}]})` | returned | green rows' keys 3, red row's 4; top keys `detail, passed, verified` |
| 436, 449 | `a_command_that_cannot_be_launched_raises_verify_error`, `an_unrunnable_command_raises_verify_error_too` | the test's command, runner raising `FileNotFoundError` / `PermissionError` | raised:VerifyError | message names the command |
| 471 | `blank_and_empty_command_entries_are_skipped` | `RS(["", "   ", "echo hi", []], C, R0)` | returned | `command_calls.0` argvs `[["echo", "hi"]]`; one row |
| 481 | `a_command_of_the_wrong_type_raises_before_anything_runs` | the test's two calls with R0 | raised:ValueError ×2 | no `command_calls` |
| 490 | `commands_that_are_not_iterable_raise_value_error` | `RS(7, C)` | raised:ValueError | |
| 495 | `a_missing_relative_or_non_directory_worktree_raises` | the test's three worktrees (`relative/path`, `<case>/missing`, a file) with R0 | raised:ValueError ×3 | no calls |
| 508 | `a_command_string_is_split_into_argv_and_never_handed_to_a_shell` | **adapted**: the test's string with `/var/out` for its `/tmp/out` (a masked recording never holds `/tmp/`), with R0 | returned | the argv equals the test's list |
| 522 | `shell_metacharacters_are_not_interpreted_by_a_real_process` | real run of the test's string, touching `<case>/shell-ran.txt` | returned | passed; that file null |
| 532 | `argv_sequences_and_a_path_worktree_are_accepted` | `RS({"$tuple": [{"$tuple": ["echo", "hi"]}]}, {"$path": C}, R0)` | returned | one call `["echo","hi"]` in `<case>`; row command `{"$tuple": ...}` |
| 573, 598, 615, 636, 643, 657 | `typecheck_and_lint_run_after_the_suite_in_order`, `every_lint_command_runs_in_list_order`, `the_snake_case_dump_the_engine_binds_is_read_and_full_suite_is_ignored`, `no_explore_means_only_the_suite`, `an_empty_typecheck_and_empty_lint_run_only_the_suite`, `a_blank_typecheck_and_blank_lint_entries_are_skipped` | the test's commands and `explore` with R0 (these entries name `uv`, found on `PATH`) | returned (×2 for 643) | the argvs in order, all in `<case>`; rows |
| 684 | `a_none_like_typecheck_or_lint_entry_is_skipped_not_run_<row>` ×8 | as the test | returned | argvs: pytest and ruff only |
| 702 | `a_real_command_that_merely_starts_with_none_letters_still_runs` | **adapted**: `write <case>/bin/nonexistent-checker` (`#!/bin/sh` line), `chmod 493`, `path_prepend <case>/bin`; then as the test with R0 | returned | its argv `["nonexistent-checker", "--strict"]` ran |
| 712 | `a_none_like_verify_command_from_the_cli_is_still_run` | `RS(["none"], C, null, R0)` | returned | argvs `[["none"]]` |
| 736 | `a_malformed_or_absent_verification_runs_only_the_suite_<row>` ×11 | as the test | returned | one argv; passed |
| 757 | `a_wrong_type_explore_entry_raises_before_anything_runs_<row>` ×6 | as the test | raised:ValueError | no calls |
| 771, 799, 814, 834 | `a_failing_typecheck_fails_the_suite_and_stops_lint`, `a_silent_failing_typecheck_still_carries_a_tail_and_a_detail`, `a_failing_lint_after_a_green_typecheck_names_the_lint_command`, `a_red_suite_command_stops_before_typecheck_runs` | the test's real commands; the never-run ones write a file under `<case>` | returned | the test's rows and detail; those files null |
| 847 | `an_unlaunchable_typecheck_raises_verify_error` | **adapted** as 702 (an executable `definitely-not-mypy` on the prepended `PATH`), runner answers `{"when": ["definitely-not-mypy"], "raise": "FileNotFoundError"}` then fine | raised:VerifyError | calls `["uv","run","pytest"]`, `["definitely-not-mypy","."]` |
| 867 | `the_engine_binds_the_real_explore_dump_into_the_run` | `RS([py(5 passed)], C, explore=<the dump as a literal>)`; the lint writes `<case>/lint-ran.txt` | returned | passed; 3 rows; that file `ran`. **in part**: the binding by `walk.bind_arguments` is the runtime's |
| 895 | `the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase` | `RS([py("print('5 passed')")], C)` | returned | the exact dict. **in part** as 867 |
| 935, 957, 978, 1014, 1073, 1112 | `a_red_commands_full_streams_are_logged_verbatim_under_its_header`, `a_clean_suite_keeps_both_logs_with_one_section_per_command_in_order` (stale logs written first), `a_command_after_a_red_one_never_runs_and_gets_no_section`, `a_stream_without_a_trailing_newline_still_ends_its_section_on_a_line_of_its_own` (scripted answers), `explore_typecheck_and_lint_get_sections_after_the_suite`, `undecodable_output_is_logged_with_replacement_characters` | as the test with `log_dir={"$path": L}` | returned | `files` `L/stdout.log`, `L/stderr.log` equal the test's texts |
| 995 | `no_log_dir_writes_nothing_and_returns_the_same_result` | `mkdir <case>/data`; `env {"XDG_DATA_HOME": "<case>/data"}` (the pass's shared data folder holds earlier cases' lock files, named by a digest of the pass's random path); `snapshot before <data>`; `RS(cmds, wt)`; `RS(cmds, wt, log_dir=L)`; `snapshot after <data>` | returned ×2 | `returned.0` same_as `returned.1`; `dirs` wt `[]`; `snapshots.after` same_as `snapshots.before` |
| 1038, 1059 | `an_unlaunchable_command_keeps_the_sections_of_the_commands_before_it`, `an_unlaunchable_first_command_leaves_both_logs_present_and_empty` | scripted runners as the test, `log_dir` L | raised:VerifyError | the log texts |
| 1096 | `a_huge_output_is_logged_in_full` | as the test, `log_dir` L | returned | `digests` of `L/stdout.log`: `length` and `sha256` equal those of the test's expected text (header, 200000 `y`, newline), written in the case as literals |
| 1127 | `an_unwritable_log_dir_raises_before_any_command_runs` | `RS(["uv run pytest"], C, R0, log_dir={"$path": "<case>/absent"})` | raised:FileNotFoundError | no calls; message contains `<case>/absent/stdout.log` |
| 1163, 1178, 1193, 1208 | `run_command_overlays_both_ids_on_the_inherited_environment`, `..._overlay_replaces_a_stale_inherited_id`, `..._without_env_never_leaks_an_inherited_id`, `..._overlay_with_one_id_still_drops_the_other_inherited_one` | `env` action with the test's inherited values (and `PATH` set to `/usr/bin:/bin`); `run_command(["<python>", "-c", PROBE], C, env=...)` | returned | the probe's JSON stdout as the test asserts |
| 1220 | `run_command_does_not_change_the_parents_environment` | as the test | returned | `environ` `AM_RUN_ID` = `outer`, `AM_CARD_ID` null |
| 1243 | `both_ids_reach_every_planned_command_including_explore_extras` | **adapted** as 702 (executables `mypy`, `ruff` on the prepended `PATH`); RE; `run_id="run-7"`, `card="e2efd21d"` | returned | 3 calls, each in `<case>` with env equal to the overlay |
| 1269 | `no_ids_call_a_strict_two_parameter_runner_exactly_as_before` | `RS(["a b", "c"], C, R0)` | returned | calls with env `absent` |
| 1290 | `the_overlay_holds_only_the_present_ids_<row>` ×4 | as the test with RE | returned | the call's env equals the row's overlay |
| 1309 | `blank_ids_count_as_absent_<row>` ×3 | as the test with R0 | returned | env `absent`; passed |
| 1322 | `a_non_string_id_raises_before_anything_runs_<row>` ×3 (`b"c-1"` as `{"$bytes": "c-1"}`) | as the test with RE | raised:ValueError | no calls; message holds the name |
| 1336 | `a_non_string_id_raises_before_the_logs_are_started` | as the test, `log_dir` L | raised:ValueError | no calls; `dirs` L `[]` |
| 1350 | `ids_do_not_change_the_result_or_the_logs` | as the test | returned ×2 | results same; the four log texts pairwise same |
| 1368 | `the_default_runner_exports_both_ids_to_a_real_command` | `env` stale ids; the test's two real runs writing `<case>/with-ids.json`, `<case>/without-ids.json` | returned ×2 | the two files as the test asserts |

Not recorded (B7): 547 (inspects `run_suite`'s signature; no behaviour). 702, 847 and 1243 are recorded
**adapted**: the pin monkeypatches `shutil.which`; the driver puts a real executable on `PATH` instead, which is the
same input to `am` (listed under `## steps, in part:` with that note).

#### plan_check (`test_plan_check.py`)

Shorthand: `P` = `<case>/.claude/plans`; `A` = the test's card `a32af745`; `F(card, P)` =
`find_validated_plan(card=..., plans_dir=...)`; `M(path, worktree)` = `mark_validated(...)`. The test's full card uuid (and its no-dash and uppercase forms) is
always passed as `{"$join": ["a32af745", "<rest>"]}`, in rows 78 and 210: a literal uuid in a recorded `given` would
make the `uuid-short` mask replace `a32af745` in every file name of the seam, failing the checks on the masked file.

| pin | name | do | expect | checks |
|---|---|---|---|---|
| 22, 27, 35, 43 | `a_plan_matches_when_the_short_id_is_its_final_segment`, `one_cards_plan_never_answers_for_another`, `only_md_files_match`, `a_missing_or_non_string_filename_matches_nothing` | the test's `matches_card` calls | returned each | the test's booleans |
| 48, 65 | `the_newest_matching_plan_wins`, `pick_plan_is_none_when_nothing_matches` | the test's `pick_plan` calls | returned each | the test's values |
| 78 | `a_full_uuid_resolves_through_dag_short_id` | **re-expressed**: a plan for `A` in P; `F` with the test's full uuid, its no-dash form, its uppercase form | returned ×3 | each found |
| 94 | `an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing` | **re-expressed**: `F(bad, P)` for each of the test's bad ids | raised:ValueError each | |
| 116 | `neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run` | **re-expressed**: `find_validated_plan("a32af745")` | raised:ValueError | message contains `plans_dir` |
| 134 | `a_missing_plans_directory_is_a_normal_answer_not_a_failure` | `F(A, repo_dir=C)`, no folder | returned | equals `{"found": false, "path": "", "validated": false}` |
| 140, 146, 167, 183, 197, 210, 221 | `a_listable_directory_with_no_matching_plan_finds_nothing`, `validated_only_when_the_marker_is_literally_present`, `a_plan_that_merely_discusses_the_marker_still_counts`, `a_near_miss_marker_is_not_validated`, `the_newest_plan_on_disk_decides`, `the_card_may_arrive_as_a_uuid_or_a_mapping`, `the_repo_dir_default_finds_the_plans_under_dot_claude` | the test's files and calls | returned each | the test's dicts (paths as `<case>/...`) |
| 228 | `an_unreadable_plan_is_found_but_not_validated_and_says_why` | the plan; `F(A, P, read={"inner": "read_file", "answers": [{"when_suffix": "a32af745.md", "raise": {"type": "PermissionError", "errno": 13, "message": "EACCES: permission denied"}}]})` | returned | found, not validated, the path, `error` contains `EACCES` and the path |
| 245, 258, 268, 276 | `a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash` (`write_bytes`), `a_directory_named_like_a_plan_is_unreadable_not_a_crash`, `a_plans_dir_that_is_a_file_reports_no_plan`, `a_successful_read_carries_no_error_key` | as the test | returned | the test's values (`error` absent for 276) |
| 281, 298, 308 | `the_gate_wants_both_found_and_validated`, `the_gate_is_closed_for_an_unreadable_plan` (read runner as 228), `the_gate_is_closed_for_anything_that_is_not_a_result_dict` | `has_validated_plan({"$returned": k})` after the finds, or on the test's plain values | returned each | the test's booleans |
| 329, 342, 356, 368, 384, 425, 441, 466 | `marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line`, `marking_a_plan_twice_leaves_the_bytes_identical`, `a_plan_with_no_trailing_newline_gains_one_before_the_marker`, `a_marked_plan_reads_back_as_validated_through_find_validated_plan`, `a_relative_plan_path_is_rooted_at_the_worktree`, `a_plan_whose_prose_mentions_the_marker_is_left_untouched`, `an_empty_plan_becomes_exactly_the_marker_line`, `an_absolute_plan_path_ignores_the_worktree` | the test's files and calls | returned each | the test's dicts and `files` texts |
| 405 | `a_relative_plan_path_without_a_worktree_is_a_caller_bug_<row>` ×3 (`none`, `empty`, `blank`) | as the test | raised:ValueError | message contains `worktree`; file unchanged |
| 418 | `a_missing_plan_file_is_not_swallowed` | as the test | raised:FileNotFoundError | |
| 452 | `a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched` | `write_bytes`; `M` | raised:UnicodeDecodeError | `files` equals `{"hex": <the bytes>}` |
| 482 | `an_empty_plan_path_is_a_caller_bug_<row>` ×3 | as the test | raised:ValueError | message contains `needs a plan_path`; `dirs` C as the test |

Not recorded (B7): 18 (reads a constant, no call); 74, 86, 110 (the private `_card_short_id` / `_plans_dir`).

#### docs_commit (`test_docs_commit.py`)

Shorthand: `R` = `repo` (`<case>/repo`); DOCS = write SPEC and PLAN with the test's texts; SPEC/PLAN = the test's
paths; `CD(...)` = `commit_documents(card_details={"$object": {"title": <the test's TITLE>}}, spec_path=SPEC,
plan_path=PLAN, worktree=R, base_branch="main")` with changes named; REC as above; TASK = `git R checkout -q -b task
main`; DRAFTS = TASK, the test's three draft commits, then DOCS; each draft is preceded by `env {"GIT_COMMITTER_DATE": d}`
and committed with `--date` (and, for A, `--author`), the dates written in git's `<epoch> <zone>` form (never ISO,
which the `time` mask would replace): author / committer A `981153306 +0530` / `1015243567 -0700`, B
`1049519228 +0100` / `1083827289 +0000`, C `1118142550 -0300` / `1152317411 +0900`; after C, `env` sets
`GIT_COMMITTER_DATE` back to `2026-01-01T00:00:00 +0000` written as `1767225600 +0000` (never unset: the step's own
commits must keep a fixed date); IGN = the test's
`.gitignore` commit. Checks on commits read `repos.R.branches`.

| pin | name | do | expect | checks |
|---|---|---|---|---|
| 24, 29, 36 | `plan_hash_is_the_first_eight_hex_of_the_sha256`, `plan_hash_has_the_shape_the_reducer_accepts` (`reducers.is_plan_hash` is milestone 1's: the shape is checked with `matches`), `plan_hash_changes_when_one_byte_of_the_plan_changes` | `plan_hash(content={"$bytes": ...})` as the test | returned each | the test's values |
| 81 | `trailer_rule_<row>` ×6 | `with_trailer(message, "a1b2c3d4")` | returned | the test's expected text |
| 267, 279 | `the_step_makes_one_commit_whose_subject_and_trailer_are_exact`, `the_returned_hash_is_the_hash_of_the_plan_file_on_disk` | R; DOCS; CD | returned | `main` has 2 commits; head message starts `docs: add spec and plan for <TITLE>` and ends `Plan-Hash: <digest>`; return equals the test's dict |
| 289, 305 | `only_the_two_declared_documents_are_committed`, `an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit` | as the test | returned | head commit's `files` equal `[PLAN, SPEC]` sorted; `trees.R.status` as the test |
| 322 | `the_step_runs_no_forbidden_git_verb_<row>` ×2 (`documents_only`, `unstamped_drafts`) | as the test, CD with REC | returned | the test's forbidden tokens and flags absent; for `unstamped_drafts` some call has `update-ref` |
| 362, 375 | `a_second_call_commits_nothing_and_returns_the_same_hash`, `a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash` (the rewrite is a `write` between the calls) | as the test | returned ×2 | the test's equalities and commit counts |
| 393 | `documents_committed_without_a_trailer_raise_instead_of_lying` | as the test | raised:UntaggedDocumentsError | `attributes` `plan_hash`, `spec_path`, `plan_path`; message holds all three; `main` 2 commits |
| 454 | `a_bad_argument_raises_value_error_before_any_git_runs_<row>` ×15 | as the test (`card_none` passes `card_details: null`; **adapted**: `/var/absolute-plan.md` for its `/tmp/absolute-plan.md`, since a masked recording never holds `/tmp/`); runner `{"inner": "empty", "record": true}` | raised:ValueError | message contains the row's needle; no `git_calls` (the pin's exploding runner) |
| 471 | `a_document_path_resolving_outside_the_worktree_is_refused` | as the test | raised:ValueError | `outside the worktree` and `<case>/escape.md`; no calls |
| 493 | `a_worktree_reached_through_a_symlink_still_works` | as the test with `symlink` | returned | hash 8 hex; 2 commits |
| 508 | `unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched` | R; DRAFTS; `capture` A, B, C shas; CD; `capture diff` (`git R diff <captured:C> task~1`) | returned | `backfilled` equals [A, C] by `same_as` captured; task newest first: docs, C', B, A' with the test's messages; A' keeps its `Co-Authored-By`; B' keeps its message but its sha `differs_from` captured B (its parent changed); A', B', C' keep the test's `author` and `committer` lines; `captured.diff` equals `""`; `main` unchanged; three trailers |
| 558, 574, 588, 612, 637, 673, 714, 732, 743, 754, 768 | `a_branch_with_nothing_unstamped_is_left_exactly_as_it_was`, `commits_below_the_first_unstamped_keep_their_shas`, `drafts_that_already_hold_the_documents_are_stamped_instead_of_raising`, `the_backfill_leaves_index_and_worktree_as_they_were`, `a_second_call_after_a_backfill_is_a_no_op`, `a_malformed_plan_hash_does_not_count_as_stamped`, `a_merge_commit_in_range_leaves_the_branch_untouched`, `a_root_commit_in_range_leaves_the_branch_untouched`, `an_unresolvable_base_leaves_the_branch_untouched`, `a_detached_head_leaves_the_branch_untouched`, `commits_reachable_from_origin_base_are_never_rewritten` | the test's setup as actions; `capture` every sha the test compares; CD (twice for 637) | returned | the test's assertions, shas by `same_as` captured |
| 653 | `the_backfill_moves_the_ref_once_and_records_it_in_the_reflog` | R; DRAFTS; `capture old_tip`; CD with REC | returned | exactly one `update-ref` call, containing `refs/heads/task`, its last element same_as `old_tip`; `reflogs "R refs/heads/task"` newest message `docs_commit: backfill Plan-Hash <digest>`, the entry two back same_as `old_tip` |
| 690 | `a_branch_moved_meanwhile_makes_the_update_ref_refuse` | R; DRAFTS; CD with runner `{"inner": "git", "answers": [{"when": ["update-ref"], "before": [{"git": [R, "commit", "-q", "--allow-empty", "-m", "racer"]}]}]}` | raised:GitError | head message `racer` |
| 787 | `a_signed_commit_is_rewritten_unsigned` | R; TASK; commit `before.txt`; `capture tree` and `parent`; `write <case>/signed-commit` with the test's object text using `<captured:tree>`, `<captured:parent>`; `git R hash-object -t commit -w <case>/signed-commit` with `capture signed`; `git R update-ref refs/heads/task <captured:signed>`; DOCS; CD | returned | `backfilled` [parent, signed] by `same_as`; the rewritten commit `signed` false, `author` holds `Signer <signer@example.com> 1000000000 +0200`, message ends with the trailer |
| 840 | `ignored_documents_are_hashed_but_not_committed_<row>` ×2 (`gitignore`, `exclude`) | as the test | returned | `{digest, [], false}`; head unchanged; status `""`; files exist |
| 860, 873, 891, 904 | `ignored_documents_run_no_add_and_no_commit` (REC), `ignored_documents_still_get_their_drafts_backfilled`, `ignored_documents_with_no_tagged_commit_do_not_raise`, `ignored_documents_track_a_plan_edited_between_runs` | as the test | returned | the test's assertions |
| 921 | `only_one_ignored_document_raises_before_any_add_<row>` ×2 (`spec`, `plan`) | as the test with REC | raised:PartlyIgnoredDocumentsError | `attributes.ignored`/`tracked`; no `add`, no `update-ref` call; head unchanged; index clean |
| 949 | `a_task_worktree_commits_the_documents_only_when_git_tracks_them_<row>` ×2 (`ignored`, `tracked`) | as the test, worktree `<case>/worktrees/task` | returned | the test's assertions (`files` of the docs commit for `tracked`) |

Nothing in `test_docs_commit.py` is left out.

#### integrate (`test_integrate.py`)

Shorthand: S0 = `repo R`, commit `a.js` and `b.js` = `shared line\n`. `tip(B, {f: t})` = `git R worktree add
<case>/scratch-<B with / as -> -b B main`, write the files, add, commit `work on B`, `git R worktree remove` it. `W` =
`<case>/integrate-wt`. `M(t)` = `merge_tip(repo_dir=R, worktree=W, integration_branch="m5-integrate",
base_branch="main", tip=t)`. LC = `tip(m5/story-a, {a.js: from story a})`, `tip(m5/story-b, {a.js: from story b})`,
`M(m5/story-a)`, `M(m5/story-b)` (a conflict). MC(files) = `tip(m5/story-a, files)`, `M(m5/story-a)`. BASE (the pin's
`_base_state`) = `capture main` (`rev-parse refs/heads/main`) after the row's setup, then `repos.R.branches.main.0.sha`
same_as it, `repos.R.head` equals `main`, `trees.R.status` equals `""` and `repos.R.refs` equals `[]`; in row 241 the
`origin/main` ref item's sha, and `main` of the observed bare origin, are instead compared with captures taken before
the first `M`. Checked in every row but 185, 779, 985. ROG = every recorded call starts `["-C", W]` and its third
item is `rev-parse`, `status` or `diff`, with no forbidden token. MARKED = the test's marker text. RESOLVED = the
test's resolver report.

| pin | name | do | expect | checks |
|---|---|---|---|---|
| 185 | `bad_arguments_raise_before_any_git_invocation_<row>` ×8 | `merge_tip` with the test's defaults and that override; runner `{"inner": "empty", "record": true}` | raised:ValueError | the test's needle; no calls |
| 202 | `a_fresh_branch_is_cut_from_the_local_base_when_there_is_no_origin` | S0; tip a; `M(m5/story-a)` | returned | created; `trees.W.branch` `m5-integrate`; merge parents `add b.js`, `work on m5/story-a` |
| 241 | `a_fresh_branch_is_cut_from_origin_base_when_origin_resolves` | as the test (bare origin, an `ahead` commit pushed to `origin/main`) | returned | created; parents `work on ahead`, `work on m5/story-a`; `W/remote-only.txt` present |
| 258 | `a_clean_merge_reports_what_was_merged` | S0; tip a; M a | returned | equals the test's dict; `merge_head` null; `W/a.js` |
| 280, 299 | `an_existing_branch_and_worktree_are_reused`, `a_removed_worktree_is_re_added_on_the_existing_branch_without_b` | as the test, last `M` with REC | returned ×2 | the test's assertions (299: the add argv equals `["-C", R, "worktree", "add", W, "m5-integrate"]`) |
| 321 | `a_tip_given_as_a_commit_sha_is_merged_and_reported_as_given` | S0; tip a; `capture tip` (`rev-parse m5/story-a`); `M("<captured:tip>")` | returned | `merged` same_as `captured.tip` |
| 336, 360, 376 | `an_already_merged_tip_is_a_stable_no_op`, `an_already_merged_tip_never_reaches_git_merge` (REC: a call has `--is-ancestor`, none has the token `merge`), `git_saying_already_up_to_date_is_also_the_no_op` (answer `{"when": ["--is-ancestor"], "error": {"message": ..., "exit_code": 1}}`) | as the test | returned each | the test's dicts; W head unchanged |
| 400, 427 | `a_conflict_is_reported_and_left_in_progress`, `a_conflict_across_several_files_lists_them_all` | LC-shaped (REC on the last call for 400) | returned ×2 | the test's dict; `files`; `W/a.js` holds `<<<<<<<`; `trees.W.merge_head` = `work on m5/story-b`; no `--abort` |
| 442 | `a_bad_tip_ref_raises_rather_than_reporting_a_conflict` | S0; `M("m5/no-such-story")` | raised:GitError | `exit_code` not 0, 1, null; `merge_head` null |
| 455 | `local_edits_the_merge_would_overwrite_raise_and_survive` | as the test | returned, raised:GitError | `argv` has `merge`; `W/b.js` unchanged; `merge_head` null |
| 487, 512 | `a_merge_left_in_progress_refuses_the_next_call`, `a_differently_spelled_worktree_path_is_still_refused_mid_merge` (`worktree="<case>/integrate-wt/./"`) | as the test | the test's mix, then raised:MergeInProgressError | message holds `never resolved`, `already in progress`, `<case>/integrate-wt`; `attributes.worktree`; `merge_head` still `work on m5/story-b`; W status and `a.js` unchanged (`capture` before, the status `raw` and with `--untracked-files=all`) |
| 525 | `a_merge_head_probe_that_fails_otherwise_is_re_raised` | as the test, answer `{"when": ["MERGE_HEAD"], "error": {"message": "forced: the probe itself broke", "exit_code": 128}}` | returned, raised:GitError | `argv` has `MERGE_HEAD` |
| 549 | `a_worktree_not_yet_registered_skips_the_probe` | S0; tip a; `M` with REC | returned | no call has `MERGE_HEAD` |
| 564 | `a_conflict_a_human_resolved_and_committed_is_merged_on_relaunch` | LC; write and commit the resolution in W; `M(a)`; `M(b)` | returned ×4 | the last two are the test's no-op dict; head `Merge branch 'm5/story-b' into m5-integrate`; `merge_head` null |
| 602 | `no_forbidden_git_operation_runs_on_any_path` | as the test, every `M` with REC | returned ×3, raised:MergeInProgressError | created, already merged, conflict; no call has the test's forbidden tokens |
| 658, 677 | `measure_merge_reports_a_merge_left_in_progress`, `measure_merge_reports_a_finished_merge` (`worktree={"$path": W}`) | as the test, `measure_merge(..., git_runner=REC)` | returned | the test's dict (`status` same_as `trees.W.status`); ROG |
| 711 | `a_touched_file_is_marked_only_with_both_marker_lines_<row>` ×7 | S0; MC with `notes.md` = the row's text (byte-exact; CRLF kept); `measure_merge(W)` | returned | `marked_files` as the row |
| 725, 739 ×3, 749, 765, 779 | `markers_in_a_file_the_merge_did_not_touch_are_ignored`, `a_touched_file_with_an_unusual_name_is_read_by_its_real_name_<row>` (`my notes.md`, `café.md`, `say "hi".md`), `a_touched_binary_file_is_scanned_as_bytes` (`write_bytes`), `a_touched_file_that_was_deleted_is_skipped`, `a_head_with_no_parent_has_nothing_touched` (`mkdir` + `git init`, no `repo` action) | as the test | returned | the test's dicts |
| 803, 815, 837 ×2, 856, 878, 892, 909, 924 | `the_gate_passes_a_finished_merge`, `the_gate_fails_a_merge_still_in_progress`, `the_gate_fails_a_finished_merge_with_a_dirty_tree_<untracked/modified>`, `the_gate_fails_a_committed_resolution_that_kept_the_markers`, `the_gate_passes_a_touched_file_with_only_an_underline`, `a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge`, `the_gate_ignores_markers_in_a_file_the_merge_did_not_touch`, `the_gate_names_every_failure_in_order` | as the test, `merge_completed_gate(result=..., worktree=W, git_runner=REC)` | returned | null, or `keys ["detail"]` with the test's substrings (924: `in_order`); `merge_head` where the test checks it; ROG |
| 942, 966 ×3 | `a_merge_head_probe_failing_otherwise_propagates_from_the_gate`, `any_other_git_failure_propagates_from_the_gate_<row>` | as the test with the forced-error answer | raised:GitError | the token in `argv`; `exit_code` |
| 985 | `the_gate_raises_for_a_worktree_that_is_not_a_repository` | `merge_completed_gate(RESOLVED, "<case>/not-a-repo")` | raised:GitError | `exit_code` not 0, 1, null |

Nothing in `test_integrate.py` is left out.

#### rollup (`test_rollup.py`)

Every case starts `{"board": "<case>/b"}` and calls `set_status(card="<card:X>", status=..., repo_dir="<case>/b")`.
Cards are made with the `card` action under the test's titles and names (`M`, `S`, `T`, ...); `obs` `board: true`.

| pin | name | do | expect | checks |
|---|---|---|---|---|
| 83, 106, 117, 141, 158, 188, 206 | `set_status_really_changes_the_card_on_the_board`, `a_second_identical_call_is_a_harmless_no_op`, `a_later_call_with_a_different_status_overwrites`, `the_first_subtask_going_in_progress_starts_story_and_milestone`, `the_last_subtask_going_done_marks_story_and_milestone_done`, `a_stale_grandparent_is_repaired_past_a_correct_parent`, `a_card_with_no_parent_rolls_nothing_up` | the test's cards, `brd update`s and calls | returned each | the test's dicts (card ids as `<card:X>`) and `board` statuses |
| 128, 134 | `a_nonexistent_card_raises_board_error`, `an_empty_card_id_raises_board_error` | `set_status("deadbeef" / "", "done")` | raised:BoardError | |
| 215, 240 | `a_blocked_sibling_counts_as_todo_when_rolling_up`, `a_parent_reported_blocked_is_not_rewritten_to_todo` | cards with `blocked_by` as the test | returned | `rolled_up` as the test; `board` |
| 264 | `the_walk_is_capped_at_sixteen_ancestors` | an 18-card chain `L0`..`L17`; `set_status(L16, in_progress)`; `set_status(L17, done)` | returned, raised:BoardError | first `rolled_up` is `L15`..`L0` in order; message contains `exceeded maximum ancestry depth`; `board.L17` = `done` |
| 305, 367 | `the_whole_rollup_walk_runs_under_the_board_lock`, `the_card_write_and_whole_walk_are_one_critical_section` | the test's cards; the call | returned | the result. **in part**: the spies on `board.show`/`board.tree` and the counting `WRITE_LOCK` are monkeypatches |
| 389 | `a_failed_rollup_releases_the_board_lock` | the test's two failing calls | raised:BoardError ×2 | `locks_free` board `<case>/b` true. **in part**: the pin probes the private in-process layer; the public lock is probed instead |
| 404 | `rollup_reenters_a_board_lock_its_own_thread_already_holds` | S; T(S); `holding` board lock of `<case>/b` with `same_thread`: `set_status(T, done)` | returned | `finished.0`; the test's dict |
| 669 | `a_nested_rollup_walk_runs_every_brd_call_under_one_flock` | **in part**: with the real `brd`, the test's cards (M, S, T, U); `set_status(T, done)` | returned | `rolled_up` `S in_progress`, `M in_progress`. The fake `brd`'s call log and flock probe are left out |
| 738, 745, 749, 753, 758, 762, 770, 777, 784 ×3, 793 ×2 | `stored_status_flattens_blocked_to_todo`, `rollup_status_is_none_without_children`, `..._is_todo_when_every_child_is_todo`, `..._counts_blocked_children_as_todo`, `..._is_done_when_every_child_is_done`, `..._is_in_progress_by_progress_not_least_advanced`, `..._accepts_a_generator` (`{"$iter": [...]}`), `..._counts_merged_children_as_done`, `rollup_status_ignores_out_of_play_children_<row>`, `rollup_status_writes_nothing_when_every_child_is_out_of_play_<row>` | the test's calls (no board) | returned each | the test's values |
| 846 ×3 | `set_status_never_overwrites_a_terminal_card_<merged/canceled/archived>` | M, S(M), T(S); `brd update` M, S `in_progress`, T the terminal status; `set_status(T, done)` | returned | `status` is the terminal status; `board.T` terminal |
| 855 ×3 | `rollup_never_overwrites_a_terminal_parent_<row>` | M, S(M), T(S); M `in_progress`, S terminal; `set_status(T, done)` | returned | `board.S` terminal; `rolled_up` lacks S |
| 864 | `rollup_skips_canceled_siblings_and_treats_merged_as_done` | M, S(M), A, B, C, D (S); S `in_progress`, A `merged`, B `canceled`, D `archived`; `set_status(C, done)` | returned | `rolled_up` S `done`, then M `done`; `board` |

The pin tests at 846-864 use an in-memory board; recorded against the real `brd` they hold the same inputs (`brd`
accepts `merged`, `canceled`, `archived`). Not recorded (B7): 434 (soak; which thread's call rolls the parents up
depends on scheduling), 644 (a fake `brd`, another process holding the lock, the monkeypatched `locks._backoff`), 696
(the monkeypatched `_timeout` and a fake `brd`), 710 (a fake `brd` and the private flock probe; the release is recorded
by 389), 718 (lock-object identity, the private `_local`, `chdir`), and the `MERGED` row of 846 (`brd` refuses an
uppercase status: `InvalidStatusError`).

### B5. Masking

The steps recording is masked by the existing `mask(body, temp_root)` (the pass folder). After the driver's own
`<case>`, `<python>` and `<card:NAME>` substitutions, what still varies between passes is:

- paths under the pass folder that are not under a case folder (the data folder in a lock or `brd` message): the
  `temp-root` mask;
- full shas: identical in both passes under B2's fixed dates, still replaced by the `sha` mask (so the committed file
  holds no 40-hex run);
- **the stamp of a preserved stale branch**: `docs_commit` names the ref `refs/am/stale/<branch>/<tip[:8]>-<UTC now as
  %Y%m%dT%H%M%SZ>` (pin `docs_commit.py` l. 359-360). No mask matches it (`time` needs dashes and colons, `run-id`
  needs a hex suffix). Add to `MASKS`, after `timeout-seconds` and before `pid`:

| Name | Matches | Placeholder |
|---|---|---|
| `stale-stamp` | `\d{8}T\d{6}Z` standing right after `/<8 lowercase hex>-` and not followed by a letter, digit or `-` | `<stamp>` |

It applies to keys too, as every string mask does. Rows in `test_masking.py`: the stamp in
`refs/am/stale/task-1/0123abcd-20261130T111236Z` is replaced, in a value and in a key; a run id
`20261130T111236Z-0123abcd` is still the `run-id` mask's; a stamp not after `/<8 hex>-` is kept. The name goes in
`test_the_readme_lists_every_mask`, the row in the README's mask table, and a line in the commit message.

If the two passes differ on any other value, add another narrow named mask the same way; never widen a mask, and
never drop a case or loosen a check to make the passes agree.

### B6. Errors, summarised

As launcher spec B6, with the seam name `steps`. In addition: a case whose setup fails, or whose answer fails its
`expect` or a check, fails `steps_failures` (`steps: <id>: ...`), and nothing is written. `brd` missing from `PATH`
fails every rollup case's setup that way; `git` missing fails nearly all.

### B7. `NOT_RECORDED.md`

The intro speaks of both seams. Steps entries:

- `## steps: <pin test name>` for each pin test not recorded at all, with the reason: `test_worktree.py` 589, 602,
  611, 834, 846, 857, 915; `test_verify.py` 547; `test_plan_check.py` 18, 74, 86, 110; `test_rollup.py` 434, 644,
  696, 710, 718; and `## steps: test_set_status_never_overwrites_a_terminal_card[MERGED]` for the uppercase row. Each
  entry also names the pin file.
- `## steps, in part: <pin test name>` for each pin test recorded in part or adapted, saying what is left out or
  changed: worktree 146, 794, 813; stale_base 139, 184; verify 508, 702, 847, 867, 895, 1243; plan_check 78, 94, 116
  (the public `find_validated_plan` instead of the private helpers); docs_commit 454 (its changed path); rollup 305,
  367, 389, 404 (`board.write_lock` held instead of `board.WRITE_LOCK`), 669.

If the record command shows a case cannot pass against the pin, remove it from `STEPS_CASES`, add `## steps: <case
id>` with what was observed, and say so in the commit message; never weaken a check to keep it.

### B8. README

`tests/scenario/README.md`: the file list gains `seams/steps_driver.py` and `steps_cases.py`; the Seam recordings
section names both seams (`unknown seam: <name>; known: launcher, steps`), describes the steps seam (a repository,
board or plan folder built from plain-data actions; the step's public functions called; the repository observed by
plain `git`), says the steps driver needs `git`, `brd` and `uv` on `PATH`, that git runs with a private config and
fixed dates, and that `<case>` and `<card:NAME>` stand for the case folder and a card's id; the Masking table gains
`stale-stamp`; the `NOT_RECORDED.md` section mentions `## steps: <test>` and `## steps, in part: <test>`.

## Tests

All in `tests/scenario/`, the scenario tier. None needs `am`, `UNLIT_PIN_AM`, `git` or `brd`; none skips. Tables use
`pytest.param(..., id=<a sentence>)` and comma-separated names. The driver is never imported.

### `test_seam_recorder.py` (modified)

| Test | Proves |
|---|---|
| `test_seam_environment_keeps_data_in_the_folder` (extended) | also: no `GIT_` variable from `environ` survives; `GIT_CONFIG_GLOBAL` names `<folder>/gitconfig`, which holds the identity and `gpgsign = false`; `GIT_CONFIG_NOSYSTEM` is `1`; both dates are `SEAM_GIT_DATE` |
| `test_run_driver_failures_are_named` (rows changed) | the messages say `the launcher driver` when called with `"launcher"`, and one row with `"steps"` says `the steps driver` |
| `test_each_seam_has_its_timeout` | `SEAMS["launcher"].timeout == DRIVER_TIMEOUT`, `SEAMS["steps"].timeout == STEPS_TIMEOUT`, and `record_seam` passes the seam's timeout (a fake driver sleeping past a 1-second seam timeout fails with `did not finish within 1`) |
| `test_main_refuses_an_unknown_seam` (text) | `known: launcher, steps` when `SEAMS` is not faked |
| `test_steps_cases_are_well_formed` | ids unique, `<group>.<name>` with a known group equal to `call`; every action has exactly one known kind; every call names a function of its group; `len(expect)` equals the number of calls (in `threads` and `holding` too); every check's op is in `CHECK_OPS` and its path starts with `returned` or `observed` |
| `test_steps_failures_accepts_the_expected_answers` | a hand-built answer for three cases (a returned, a raised, a two-call case with a `same_as` check), raw and masked, gives `[]` with `STEPS_CASES` replaced by those three (monkeypatched in `steps_cases`) |
| `test_steps_failures_names_each_failure` (table) | rows: ids out of order; a missing case; a setup failure; returned where raised was expected; the wrong error type; too few entries; each op of `CHECK_OPS` failing once. Each gives one line starting with the right `<id>: ` |
| `test_each_check_op_passes_and_fails` (table) | each op on one passing and one failing hand-built value |

### `test_masking.py` (modified)

The `stale-stamp` rows of B5 and the mask list.

### `test_seam_recordings.py` (modified)

| Test | Proves |
|---|---|
| `test_the_steps_recording_passes_its_checks` | `steps_failures(load(SEAMS_DIR / "steps.json")) == []` |
| `test_the_steps_recording_shows_its_placeholders` | the text holds `<case>/`, `<sha:`, `<stamp>` and `<card:` |
| `test_no_steps_case_is_both_recorded_and_listed` | every `## steps: ` and `## steps, in part: ` heading is in literal lists in this test (B7's), no `## steps: ` heading names a recorded case id, and each `in part` heading's pin test maps to a recorded case (a literal map in this test) |
| `test_each_seam_recording_holds_no_raw_varying_value` (extended) | `RAW_VALUES` gains `("a stale ref's time stamp", r"/[0-9a-f]{8}-\d{8}T\d{6}Z")` |
| `_listed` | takes the heading prefix, so launcher and steps entries are read apart |

### Proved by the record command, not by `pytest`

That the driver works, that every case passes against the pin, and that two passes mask to identical bytes is
proved only by `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.seam_recorder` (both
seams). A zero exit, `steps.json` written and `launcher.json` unchanged (`git diff --exit-code
tests/scenario/recordings/seams/launcher.json`) are the proof.

## Out of scope

- **Replay** of the steps recording in milestone 4, and expanding `<case>`, `<card:NAME>` there.
- **`test_reducers.py`**, and the `reducers.stale_branch_gate` / `reducers.is_plan_hash` halves of carried tests:
  milestone 1 (pure).
- The runtime (`walk`, binding, checkpoint, compile, engine, dispatch): milestone 4's own tests and the full
  recordings.
- Lock internals: the in-process lock layers, lock timeouts and backoff, flock files (B7).
- **CI**: the record command needs the pin and is not run in CI.
- Any change to `unlit/`, `recording.py`, `seam_recording.py`, `sandbox.py`, `recorder.py`, the launcher driver,
  `pyproject.toml`, `ruff.toml`, the profile, guards, CI, or the pin checkout.

## Verification before finishing

- `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q`: all pass, no skips.
- `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.seam_recorder` exits 0, writes
  `recordings/seams/steps.json`, and leaves `recordings/seams/launcher.json` byte-identical; then `uv run pytest
  tests/scenario -q` again on the committed files.
- `git -C /home/mtts/Code/agent-manager-pin status --porcelain` is empty and its HEAD is still `74cc2a0`.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green, with no new `enforcement` entry.
- The commit message says `recorded: seam steps (<n> cases, masked, two identical passes), against am 74cc2a0`,
  that the launcher seam was recorded again unchanged, lists the `NOT_RECORDED.md` entries, the `stale-stamp` mask,
  and any case removed.

## Notes for the planner

- Suggested tasks:
  1. The `stale-stamp` mask with its rows, README row and the `MASK_PLACEHOLDERS` docstring (B5). Pure.
  2. `seam_recorder.py`: `Seam.timeout`, `run_driver`'s name, `seam_environment`'s git isolation, with their tests
     (B2). Pure.
  3. `steps_cases.py`: `STEP_GROUPS`, `STEP_FUNCTIONS`, `ACTION_KINDS`, `CHECK_OPS`, the check evaluator and
     `steps_failures`, with their tests on hand-built values (B3). Pure; no case data yet beyond the test's own.
  4. The steps driver (B1), with a first slice of cases (the worktree group) and the record command run for `steps`
     on that slice. Needs the pin.
  5. - 9. One task per remaining group (stale_base with worktree's helpers, verify, plan_check, docs_commit,
     integrate, rollup): its rows of B4 as `STEPS_CASES` entries, any driver support the group needs, the record
     command run for `steps`.
  10. `SEAMS` registration, `NOT_RECORDED.md` (B7), README (B8), `test_seam_recordings.py`, the final record of both
      seams and the committed `steps.json`.
- Build each case by reading the pin test it carries; keep its literal values. The check list is the pin test's
  assertions, nothing weaker; a check that cannot be expressed with `CHECK_OPS` gets a new op with a test row.
- Run the driver on a group alone while building it: a temporary request file with that group's cases and
  `uv run --project /home/mtts/Code/agent-manager-pin python tests/scenario/seams/steps_driver.py <request>`, in a
  temporary folder with the same environment (`seam_environment`); never against this repository's git.
- The threaded cases (631, 685, 1076) must be deterministic to pass two passes: if one is not after `order: sorted`
  and the barrier, move it to B7 with what differed; never loosen its checks.
- Never use `pkill`, `killall` or a pattern kill while debugging; stop a stuck command with `timeout`.

---

## Where the plan departs from the spec

Each departure was forced by running the spec's design against the pin; none weakens a pin assertion.

1. **A second new mask, `docs-scratch`** (B5 allows "another narrow named mask"). `docs_commit`'s backfill writes each
   rebuilt commit through `tempfile.TemporaryDirectory(prefix="agent-manager-docs-commit-")`, and that folder (with a
   random 8-character suffix) lands in the recorded `hash-object` argv of the two cases that record git calls over a
   backfill (`docs_commit.the_step_runs_no_forbidden_git_verb_unstamped_drafts`,
   `docs_commit.the_backfill_moves_the_ref_once_and_records_it_in_the_reflog`). The mask replaces only the 8 characters
   right after `/agent-manager-docs-commit-` with `<scratch>`. It goes after `stale-stamp`, before `pid`.
2. **`seam_environment` also sets `TMPDIR` to `<folder>/scratch`** (created), so that scratch folder lies inside the
   pass folder (the `temp-root` mask turns it into `<tmp>/scratch/...`) instead of the system `/tmp/`, which a masked
   recording never holds. It honours "every data folder inside the pass folder". The launcher recording comes out
   byte-identical (checked against the pin).
3. **`RAW_VALUES`' 40-hex pattern is anchored** (`(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])`), the same whole-token
   definition the `sha` mask uses. `verify.a_huge_output_is_logged_in_full` records a sha256 (64 hex) in its `digests`
   observation exactly as B1d prescribes; the unanchored pattern matched 40 hex inside it. A real sha still fails the
   test. `RAW_VALUES` also gains the stale stamp (B6) and an unmasked `docs-scratch` suffix.
4. **Action kinds with shared names.** B1b's call action takes an `env` option and the `git` action a `capture`
   option, which are also kind names. The driver and `steps_cases.action_kind` read an action's kind as its one key
   naming a kind whose other keys are all that kind's options.
5. **Builders file.** The case data is split into one `steps_cases_<group>.py` per group (B3 allows it); their shared
   builders live in `tests/scenario/steps_builders.py` (`xarch where`: support, scenario tier), since a group module
   importing them from `steps_cases.py`, which imports the group modules, would be circular.
6. **More `## steps, in part:` entries than B7 lists.** `worktree` 747, 771, 1127, 1186: the pin also probes the private
   `_repo_lock` and the flock from another process; the cases probe the public `git_lock` from a thread (B4's table
   says so but B7 did not list them). `test_no_steps_case_is_both_recorded_and_listed` holds the complete lists.
7. **Case ids of parametrize rows** follow the pin's ids with `-` turned into `_` where those are folder names, else
   pytest's own fallback or the table's word: `verify` 684 `none_like0`..`none_like7`, 130 `_1/_2/_300`, 142
   `_SIGKILL/_SIGTERM/_SIGSEGV`; `plan_check` 405/482 `none/empty/blank`; `docs_commit` 454
   `overrides0`..`overrides14` (`card_none` is `overrides9`, the `/var/absolute-plan.md` row is `overrides6`);
   `integrate` 739 `_my_notes_md/_cafe_md/_say_hi_md`.
8. **Checks follow the pin test where the table paraphrased it**, always as strong or stronger: e.g. `plan_check` 452
   and 342 compare `git hash-object` captures before/after (the table's `{"hex": ...}` of a 20-byte file is 40 hex,
   which the `sha` mask rewrites); `integrate` 241 checks the `origin/main` ref item instead of `refs == []`
   (`git fetch` also writes `refs/remotes/origin/HEAD`); `integrate` parent checks compare shas, not only subjects;
   `verify` 995 takes its `after` snapshot between the two calls, as the pin does; `rollup` 855 writes "`rolled_up`
   lacks S" as one `lacks` per status S could carry. Literal 40-hex or 48-hex inputs in a `given` (worktree 102's
   porcelain, integrate 749's bytes, plan_check 452's bytes) are written so no mask rewrites the recorded `given`
   (`$join` halves, uppercase or spaced hex). Pin preconditions read before a call (`rollup` 83's and 197's `todo`)
   are not observable after it and are not checked.
9. **The record command for `steps` is run in every group task** (the spec's task list asks for it), so `steps.json`
   is committed from Task 4 on and grows with each group; `test_the_steps_recording_passes_its_checks` is added in
   Task 4 and is each later task's failing test.

## Global Constraints

- Milestone 0 records `am` at the steps seam: given a repository in a known state, what the step returns and what the repository looks like after (design l. 170, 174, 193-199).
- A seam that cannot be driven from outside `am` without reaching its private parts is listed and skipped, not forced (design l. 198-199).
- Values that vary between runs are replaced by stable placeholders; the same recording made twice must be identical (design l. 221-224).
- Masks are named and narrow; a new varying value gets a new named mask, an existing one is never widened.
- A recording is made only if it passes against `am`; otherwise it is listed with the reason.
- Recordings are committed; after milestone 0 they change only by a pull request that says why.
- Recording uses temporary data folders, never the maintainer's real `am` data, board or this repository's git; every `am` and `brd` call runs with `XDG_DATA_HOME` and every data folder inside the pass folder.
- Board changes are expressed as board state (statuses), not as `brd` command lines.
- The driver may import `agent_manager`, call only PUBLIC names of this seam, take plain data, print plain data, live under `tests/scenario/seams/`, run as `uv run --project $UNLIT_PIN_AM python <script>`, and never be imported by a test. A case that needs a private name is listed in `NOT_RECORDED.md`, not forced.
- Cases come from the pin's `tests/steps/`, except `test_reducers.py`.
- Missing `UNLIT_PIN_AM` fails recording with a clear message, never a skip.
- No engine code: nothing under `unlit/`; nothing but the drivers imports `agent_manager`; nothing imports `unlit`.
- Never edit the pin checkout, never `uv tool install`, never touch `~/.local`.
- Everything under `tests/scenario/`; recordings committed under `tests/scenario/recordings/`.
- `uv run xarch where tests/scenario/<file>` before creating a file. No `#` comments, contract-only docstrings, no `print` (use `sys.stdout.write`); never loosen the profile, a guard or a gate. Lines at most 140 characters (`ruff.toml`).
- Scenario test code imports from `tests/scenario/` only (plus stdlib and `pytest`); no test imports a `_` name from another file.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; also `uv run pytest tests/scenario -q` and the record command for what this card adds; the commit message says what was recorded.
- `uv run pytest tests/scenario -q` passes with no `am`, no `UNLIT_PIN_AM`, no `git` or `brd` needed by a test, and no skips.
- Never use `pkill`, `killall` or a pattern kill; stop a stuck command with `timeout` (for example `timeout 2400 ...`).
- The record command: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.seam_recorder [SEAM ...]`. After every run of it, `git -C /home/mtts/Code/agent-manager-pin status --porcelain` is empty and its HEAD is still `74cc2a0`.

## Review Focus

- **The maintainer's own git settings leaking into a recording** (a `GIT_DIR`, `GIT_AUTHOR_NAME`, a global `commit.gpgsign = true`, a system config): the driver must see none of them, or shas, authors and signatures would differ from machine to machine. Pinned by the extended `test_seam_environment_keeps_data_in_the_folder` (Task 2).
- **An action whose option shares a kind's name** (`{"call": ..., "env": {...}}`, `{"git": [...], "capture": "x"}`): it must read as a call / a git action, never as an `env` / `capture` action, or the case runs the wrong thing silently. Pinned by `test_action_kind_reads_options_that_share_a_kind_name` (Task 3).
- **A check whose path no longer exists in the answer** (a renamed key in `am`'s result, a missing observation): it must fail, not pass vacuously — except `absent`. Pinned by the row "a missing path fails every op but absent" of `test_each_check_op_passes_and_fails` (Task 3).
- **A case answered by a setup failure** (`git` or `brd` missing from `PATH`, a fixture command failing): it must fail `steps_failures` with `<id>: setup failed: ...` so nothing is written. Pinned by the row "a setup failure" of `test_steps_failures_names_each_failure` (Task 3).
- **A raw varying value surviving masking** (the stale ref's UTC stamp, a 40-hex sha, a `/tmp/` path, a uuid): the committed file must hold none. Pinned by `RAW_VALUES` gaining the stale stamp and by `test_the_steps_recording_shows_its_placeholders` (Task 11), and by the `stale-stamp` mask's rows (Task 1).

---

## File structure

| File | Task | Holds |
|---|---|---|
| `tests/scenario/masking.py` | 1 | the `stale-stamp` and `docs-scratch` masks |
| `tests/scenario/test_masking.py` | 1 | their rows; the README mask list |
| `tests/scenario/test_recordings.py` | 1 | only `MASK_PLACEHOLDERS`' docstring |
| `tests/scenario/seam_recorder.py` | 2, 4 | `SEAM_GIT_DATE`, `Seam.timeout`, `run_driver(name, ...)`, `seam_environment`'s git isolation and `TMPDIR` (2); `STEPS_TIMEOUT` and `SEAMS["steps"]` (4) |
| `tests/scenario/test_seam_recorder.py` | 2, 3, 4 | the recorder's new behaviour (2); the steps cases' well-formedness, `steps_failures`, every check op, `action_kind`, `calls_of` (3); `steps` registered (4) |
| `tests/scenario/steps_builders.py` | 3 | builders returning the driver's plain data (actions, runners, argument objects, paths, checks) |
| `tests/scenario/steps_cases.py` | 3 | `STEP_GROUPS`, `STEP_FUNCTIONS`, `ACTION_KINDS`, `ACTION_OPTIONS`, `CHECK_OPS`, `action_kind`, `calls_of`, `value_at`, `passes`, `case_failures`, `steps_failures`, `STEPS_CASES` gathered from the group modules |
| `tests/scenario/steps_cases_<group>.py` ×7 | 3 (stub), 4-10 | `<GROUP>_CASES`, each group's cases in pin line order |
| `tests/scenario/seams/steps_driver.py` | 4 | the steps driver (B1) |
| `tests/scenario/test_seam_recordings.py` | 4, 11 | `test_the_steps_recording_passes_its_checks` and `RAW_VALUES` (4); the placeholders, the `NOT_RECORDED.md` lists, `_listed(prefix)` (11) |
| `tests/scenario/recordings/seams/steps.json` | 4-11 | written only by the record command |
| `tests/scenario/NOT_RECORDED.md` | 11 | the steps entries (B7) |
| `tests/scenario/README.md` | 1, 11 | the two mask rows (1); the file list, the steps seam, the `NOT_RECORDED.md` headings (11) |

Unchanged: `recording.py`, `seam_recording.py`, `sandbox.py`, `recorder.py`, `seams/launcher_driver.py`,
`recordings/one_card_run.json`, `recordings/seams/launcher.json` (recorded again in Task 11 and byte-identical).

## How to work through the tasks

- Work in the worktree root. Each patch is applied with `git apply` from a heredoc exactly as written; each new file
  is written with exactly the content shown. If a patch does not apply, stop and report.
- Before creating a file, run `uv run xarch where <path>`; every new file here reads "support, scenario tier".
- The record command needs `git`, `brd` and `uv` on `PATH` and the pin clean at `74cc2a0`. It records both passes of
  every steps case (371 cases at the end, about 3-4 minutes per run on the planner's machine); always run it under
  `timeout 2400`. After it, check `git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing.
- To debug one group without the whole record command, run its cases alone through the driver with the recorder's
  own environment (nothing is written to the repository):

```bash
timeout 1200 uv run python - <<'EOF_RUN'
import json, os, sys, tempfile
from pathlib import Path
from tests.scenario import steps_cases
from tests.scenario.masking import mask
from tests.scenario.seam_recorder import SEAMS, driver_command, run_driver, seam_environment
from tests.scenario.recorder import pin_checkout

GROUP, NEEDLE = "worktree", ""
cases = [case for case in steps_cases.STEPS_CASES if case["call"] == GROUP and NEEDLE in case["id"]]
pin = pin_checkout({"UNLIT_PIN_AM": "/home/mtts/Code/agent-manager-pin"})
with tempfile.TemporaryDirectory(prefix="unlit-seam-steps-") as folder:
    root = Path(folder)
    request = root / "request.json"
    request.write_text(json.dumps({"work": str(root / "work"), "cases": [{k: c[k] for k in ("id", "call", "given")} for c in cases]}))
    answers = run_driver("steps", driver_command(pin, SEAMS["steps"].driver), request, root, seam_environment(os.environ, root), 1200)
    masked = mask({"cases": answers}, root)
for case, raw, hidden in zip(cases, answers, masked["cases"]):
    for line in steps_cases.case_failures(case, raw) + ["MASKED " + l for l in steps_cases.case_failures(case, hidden)]:
        sys.stdout.write(line + "\n")
sys.stdout.write(f"{len(cases)} cases checked\n")
EOF_RUN
```

---

### Task 1: The `stale-stamp` and `docs-scratch` masks

**Files:**
- Modify: `tests/scenario/masking.py` (`MASKS`, two patterns, two stages)
- Modify: `tests/scenario/README.md` (two rows of the Masking table)
- Modify: `tests/scenario/test_recordings.py` (`MASK_PLACEHOLDERS`' docstring only)
- Test: `tests/scenario/test_masking.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `masking.MASKS` gains `Mask("stale-stamp", "<stamp>", ...)` and `Mask("docs-scratch", "<scratch>", ...)`,
  after `timeout-seconds`, before `pid`. `mask(body, root)` replaces `\d{8}T\d{6}Z` standing right after `/<8 hex>-`
  (and followed by no letter, digit or `-`) with `<stamp>`, and the 8 characters `[A-Za-z0-9_]{8}` standing right after
  `/agent-manager-docs-commit-` (and followed by no letter, digit or `_`) with `<scratch>`, in values and keys.

- [ ] **Step 1: Write the failing tests** (the rows of B5 and the `docs-scratch` rows, the mask list)

```bash
git apply <<'EOF_PATCH'
diff --git a/tests/scenario/test_masking.py b/tests/scenario/test_masking.py
index 4cbf415..0c659d3 100644
--- a/tests/scenario/test_masking.py
+++ b/tests/scenario/test_masking.py
@@ -90,6 +90,21 @@ def _one_card_body(seed, root, subject="base", status="done"):
             {"message": "Command '['<python>', '-c', 'x']' timed out after <seconds> seconds"},
             id="timeout-seconds: the seconds a timed-out command had left become <seconds>",
         ),
+        pytest.param(
+            {"preserved_ref": "refs/am/stale/task-1/0123abcd-20261130T111236Z"},
+            {"preserved_ref": "refs/am/stale/task-1/0123abcd-<stamp>"},
+            id="stale-stamp: a preserved stale branch's time stamp becomes <stamp>",
+        ),
+        pytest.param(
+            {"refs/am/stale/task-1/0123abcd-20261130T111236Z": "old tip"},
+            {"refs/am/stale/task-1/0123abcd-<stamp>": "old tip"},
+            id="stale-stamp: the stamp is replaced in a key too",
+        ),
+        pytest.param(
+            {"argv": ["hash-object", "-w", "<tmp>/scratch/agent-manager-docs-commit-7_0mr9lj/commit"]},
+            {"argv": ["hash-object", "-w", "<tmp>/scratch/agent-manager-docs-commit-<scratch>/commit"]},
+            id="docs-scratch: the random suffix of docs_commit's scratch folder becomes <scratch>",
+        ),
         pytest.param({"pid": 3178}, {"pid": "<pid:1>"}, id="pid: a process id becomes <pid:1>"),
         pytest.param({"host": "desktop"}, {"host": "<host>"}, id="host: a host name becomes <host>"),
         pytest.param({"duration": 0.0317}, {"duration": "<duration>"}, id="duration: a duration becomes <duration>"),
@@ -124,12 +139,20 @@ def test_temp_root_is_masked_in_its_given_and_resolved_spellings(tmp_path):
         pytest.param({"reason": "bwrap true timed out after 10s"}, id="a probe's whole-second timeout is kept"),
         pytest.param({"reason": "gave up after 9.5 seconds"}, id="seconds without timed out are kept"),
         pytest.param({"ratio": "0.75"}, id="a bare decimal is kept"),
+        pytest.param({"ref": "refs/am/stale/task-1/x-20261130T111236Z"}, id="a stamp not after a slash and 8 hex is kept"),
+        pytest.param({"ref": "refs/am/stale/task-1/0123abcd-20261130T111236Z-later"}, id="a stamp followed by a dash is kept"),
+        pytest.param({"path": "<tmp>/scratch/other-prefix-7_0mr9lj/commit"}, id="a random suffix after another prefix is kept"),
+        pytest.param({"path": "<tmp>/agent-manager-docs-commit-7_0mr9lj9/commit"}, id="a suffix longer than 8 is kept"),
     ],
 )
 def test_values_that_do_not_vary_are_kept(body):
     assert mask(body, ROOT) == body
 
 
+def test_a_run_id_stays_the_run_id_masks_own():
+    assert mask({"run_id": "20261130T111236Z-0123abcd"}, ROOT) == {"run_id": "<run:1>"}
+
+
 def test_one_value_gets_one_placeholder_as_value_substring_and_key():
     body = {
         "cards": {"subtask": UUID_T},
@@ -288,6 +311,8 @@ def test_the_readme_lists_every_mask():
         "sha",
         "hex32",
         "timeout-seconds",
+        "stale-stamp",
+        "docs-scratch",
         "pid",
         "host",
         "duration",
EOF_PATCH
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_masking.py -q`
Expected: 4 failed — the two `stale-stamp` rows and the `docs-scratch` row of `test_each_mask_replaces_its_values`
(the value comes back unmasked), and `test_the_readme_lists_every_mask` (the list differs). The "is kept" rows pass.

- [ ] **Step 3: Add the masks, their README rows and the docstring**

```bash
git apply <<'EOF_PATCH'
diff --git a/tests/scenario/README.md b/tests/scenario/README.md
index 43448b6..4c083ce 100644
--- a/tests/scenario/README.md
+++ b/tests/scenario/README.md
@@ -115,6 +115,8 @@ placeholder. The masks, in the order `mask` applies them:
 | `sha` | 40 lowercase hex, as a whole token | `<sha:N>` |
 | `hex32` | 32 lowercase hex, as a whole token (lease tokens, store ids) | `<hex32:N>` |
 | `timeout-seconds` | a decimal number with a fraction (`\d+\.\d+`) standing exactly between `timed out after ` and ` seconds`: the time a timed-out command had left | `<seconds>` |
+| `stale-stamp` | the UTC stamp (`\d{8}T\d{6}Z`) of a preserved stale branch's ref, standing right after `/<8 lowercase hex>-` and followed by no letter, digit or `-` (`docs_commit` names the ref `refs/am/stale/<branch>/<tip[:8]>-<stamp>`) | `<stamp>` |
+| `docs-scratch` | the 8-character random suffix (`[A-Za-z0-9_]{8}`) of the scratch folder `docs_commit`'s backfill makes with `tempfile`, standing right after `/agent-manager-docs-commit-` and followed by no letter, digit or `_` | `<scratch>` |
 | `pid` | the integer value of a field named `pid` | `<pid:N>` |
 | `host` | the string value of a field named `host` | `<host>` |
 | `duration` | the number value of a field named `duration` (`null` stays) | `<duration>` |
diff --git a/tests/scenario/masking.py b/tests/scenario/masking.py
index 83712cb..226d2a3 100644
--- a/tests/scenario/masking.py
+++ b/tests/scenario/masking.py
@@ -35,6 +35,8 @@ MASKS = (
     Mask("sha", "<sha:N>", "40 lowercase hex, as a whole token"),
     Mask("hex32", "<hex32:N>", "32 lowercase hex, as a whole token"),
     Mask("timeout-seconds", "<seconds>", "a decimal number with a fraction between `timed out after ` and ` seconds`"),
+    Mask("stale-stamp", "<stamp>", "a preserved stale branch's UTC stamp, 8 digits T 6 digits Z, right after `/<8 hex>-`"),
+    Mask("docs-scratch", "<scratch>", "the random suffix of docs_commit's scratch folder, after `/agent-manager-docs-commit-`"),
     Mask("pid", "<pid:N>", "the integer value of a field named pid"),
     Mask("host", "<host>", "the string value of a field named host"),
     Mask("duration", "<duration>", "the number value of a field named duration"),
@@ -52,6 +54,8 @@ TIME = _token(r"\d{4}-\d{2}-\d{2}([T ])\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(Z|[+-]\d{
 SHA = _token(r"[0-9a-f]{40}")
 HEX32 = _token(r"[0-9a-f]{32}")
 TIMEOUT_SECONDS = re.compile(r"(?<=timed out after )\d+\.\d+(?= seconds)")
+DOCS_SCRATCH = re.compile(r"(?<=/agent-manager-docs-commit-)[A-Za-z0-9_]{8}(?![A-Za-z0-9_])")
+STALE_STAMP = re.compile(r"(?<=/[0-9a-f]{8}-)\d{8}T\d{6}Z(?![A-Za-z0-9-])")
 
 
 def _walk_strings(value: object) -> Iterator[str]:
@@ -142,6 +146,8 @@ def _stages(body: dict, temp_root: Path) -> list[Callable[[str], str]]:
     learn(_numbered(SHA, texts, "sha"))
     learn(_numbered(HEX32, texts, "hex32"))
     learn(lambda text: TIMEOUT_SECONDS.sub("<seconds>", text))
+    learn(lambda text: STALE_STAMP.sub("<stamp>", text))
+    learn(lambda text: DOCS_SCRATCH.sub("<scratch>", text))
     return stages
 
 
diff --git a/tests/scenario/test_recordings.py b/tests/scenario/test_recordings.py
index 183452e..0bf4da2 100644
--- a/tests/scenario/test_recordings.py
+++ b/tests/scenario/test_recordings.py
@@ -28,7 +28,8 @@ FIELD_PLACEHOLDERS = {"pid": re.compile(r"<pid:\d+>"), "host": re.compile(r"<hos
 """The only string each masked field may hold; null is kept too."""
 
 MASK_PLACEHOLDERS = ["<tmp>", "<run:1>", "<uuid:3>", "<uuid8:3>", "<time:1:", "<sha:1>", "<hex32:1>", "<pid:1>", "<host>", "<duration>"]
-"""One placeholder of each mask `one_card_run` meets, all of which its masked recording holds; it meets no `timeout-seconds`."""
+"""One placeholder of each mask `one_card_run` meets, all of which its masked recording holds; it meets no `timeout-seconds`,
+no `stale-stamp` and no `docs-scratch`."""
 
 
 def _texts(value, path):
EOF_PATCH
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/scenario/test_masking.py tests/scenario/test_recordings.py -q && uv run ruff check tests/scenario`
Expected: all pass; `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add tests/scenario/masking.py tests/scenario/test_masking.py tests/scenario/README.md tests/scenario/test_recordings.py
git commit -m "test: mask a preserved stale branch's stamp and docs_commit's scratch folder suffix

New masks stale-stamp (<stamp>) and docs-scratch (<scratch>), each narrow and named."
```

### Task 2: The recorder isolates git, names its driver, and gives each seam its timeout

**Files:**
- Modify: `tests/scenario/seam_recorder.py`
- Test: `tests/scenario/test_seam_recorder.py`

**Interfaces:**
- Consumes: `sandbox.GIT_VARIABLE_PREFIX` (`"GIT_"`), `sandbox.write_git_config(path) -> Path`.
- Produces: `SEAM_GIT_DATE = "2026-01-01T00:00:00 +0000"`; `Seam(driver, cases, failures, timeout: float = DRIVER_TIMEOUT)`;
  `run_driver(name: str, command, request, cwd, env, timeout=DRIVER_TIMEOUT) -> list[dict]` whose errors say
  `the <name> driver ...`; `seam_environment(environ, folder)` also drops every `GIT_` variable, writes
  `folder/gitconfig`, sets `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_NOSYSTEM=1`, both git dates, and `TMPDIR=folder/scratch`
  (created). `_masked_pass` passes `seam.timeout`.

- [ ] **Step 1: Write the failing tests** (`test_seam_environment_keeps_data_in_the_folder` extended, `run_driver`'s
  calls given a name and a `steps` row, `test_each_seam_has_its_timeout` for the launcher and for `record_seam`)

```bash
git apply <<'EOF_PATCH'
diff --git a/tests/scenario/test_seam_recorder.py b/tests/scenario/test_seam_recorder.py
index 94480e7..b028038 100644
--- a/tests/scenario/test_seam_recorder.py
+++ b/tests/scenario/test_seam_recorder.py
@@ -14,8 +14,11 @@ from tests.scenario.recorder import DIFF_LINES, Pin, RecordingError, passes_diff
 from tests.scenario.recording import dump, load
 from tests.scenario.seam_recorder import (
     CALLS,
+    DRIVER_TIMEOUT,
     LAUNCHER_CASES,
     RUN_CALLS,
+    SEAM_GIT_DATE,
+    SEAMS,
     STEP_CALLS,
     Seam,
     driver_command,
@@ -312,7 +315,16 @@ def _driver(tmp_path, drifts=False, observed="{}"):
 
 
 def test_seam_environment_keeps_data_in_the_folder(tmp_path):
-    environ = {"VIRTUAL_ENV": "/venv", "AM_DATA_DIR": "/am", "XDG_CACHE_HOME": "/cache", "UV_CACHE_DIR": "/uv", "PATH": "/bin"}
+    environ = {
+        "VIRTUAL_ENV": "/venv",
+        "AM_DATA_DIR": "/am",
+        "XDG_CACHE_HOME": "/cache",
+        "UV_CACHE_DIR": "/uv",
+        "PATH": "/bin",
+        "GIT_DIR": "/elsewhere/.git",
+        "GIT_AUTHOR_NAME": "someone",
+        "GIT_CONFIG_GLOBAL": "/home/someone/.gitconfig",
+    }
 
     env = seam_environment(environ, tmp_path)
 
@@ -326,6 +338,19 @@ def test_seam_environment_keeps_data_in_the_folder(tmp_path):
     )
     assert [(tmp_path / name).is_dir() for name in ("data", "config", "state")] == [True, True, True]
     assert (env["XDG_CACHE_HOME"], env["UV_CACHE_DIR"], env["PATH"]) == ("/cache", "/uv", "/bin")
+    assert sorted(name for name in env if name.startswith("GIT_")) == [
+        "GIT_AUTHOR_DATE",
+        "GIT_COMMITTER_DATE",
+        "GIT_CONFIG_GLOBAL",
+        "GIT_CONFIG_NOSYSTEM",
+    ]
+    assert env["GIT_CONFIG_GLOBAL"] == str(tmp_path / "gitconfig")
+    config = (tmp_path / "gitconfig").read_text(encoding="utf-8")
+    assert [line for line in ("name = scenario tests", "email = scenario@example.com", "gpgsign = false") if line not in config] == []
+    assert env["GIT_CONFIG_NOSYSTEM"] == "1"
+    assert env["TMPDIR"] == str(tmp_path / "scratch")
+    assert (tmp_path / "scratch").is_dir()
+    assert (env["GIT_AUTHOR_DATE"], env["GIT_COMMITTER_DATE"]) == (SEAM_GIT_DATE, SEAM_GIT_DATE)
 
 
 def test_driver_command_runs_python_in_the_pin(tmp_path, monkeypatch):
@@ -352,7 +377,7 @@ def test_run_driver_returns_the_cases(tmp_path):
         "sys.stdout.write(json.dumps({'cases': [{'id': c['id'], 'returned': 1} for c in request['cases']]}))",
     )
 
-    cases = run_driver(command, _request(tmp_path, ("a", "b")), tmp_path, dict(os.environ))
+    cases = run_driver("launcher", command, _request(tmp_path, ("a", "b")), tmp_path, dict(os.environ))
 
     assert cases == [{"id": "a", "returned": 1}, {"id": "b", "returned": 1}]
 
@@ -365,29 +390,44 @@ def test_run_driver_gives_the_driver_no_stdin_and_its_own_session(tmp_path):
         "sys.stdout.write(json.dumps({'cases': [answer]}))",
     )
 
-    cases = run_driver(command, _request(tmp_path), tmp_path, dict(os.environ))
+    cases = run_driver("launcher", command, _request(tmp_path), tmp_path, dict(os.environ))
 
     assert (cases[0]["stdin_empty"], cases[0]["own_session"]) == (True, True)
 
 
 @pytest.mark.parametrize(
-    "lines, timeout, words",
+    "name, lines, timeout, words",
     [
         pytest.param(
+            "launcher",
             ["import sys", "sys.stderr.write('driver broke\\n')", "sys.exit(1)"],
             30,
             ["the launcher driver exited 1", "driver broke"],
             id="a driver that exits 1 is named with its stderr",
         ),
-        pytest.param(["import sys", "sys.stdout.write('not json')"], 30, ["printed no cases: not json"], id="junk on stdout is named"),
         pytest.param(
+            "launcher",
+            ["import sys", "sys.stdout.write('not json')"],
+            30,
+            ["the launcher driver printed no cases: not json"],
+            id="junk on stdout is named",
+        ),
+        pytest.param(
+            "launcher",
             ["import sys", 'sys.stdout.write(\'{"cases": [{"id": "other"}]}\')'],
             30,
-            ["answered for ['other'], asked for ['x']"],
+            ["the launcher driver answered for ['other'], asked for ['x']"],
             id="answers for other ids are named",
         ),
-        pytest.param(["import time", "time.sleep(30)"], 1, ["did not finish within 1 seconds"], id="a driver past its timeout is named"),
         pytest.param(
+            "launcher",
+            ["import time", "time.sleep(30)"],
+            1,
+            ["the launcher driver did not finish within 1 seconds"],
+            id="a driver past its timeout is named",
+        ),
+        pytest.param(
+            "launcher",
             [
                 "import subprocess, sys, time",
                 "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])",
@@ -397,14 +437,21 @@ def test_run_driver_gives_the_driver_no_stdin_and_its_own_session(tmp_path):
             ["did not finish within 1 seconds"],
             id="a driver whose child holds its output is killed with its whole group",
         ),
+        pytest.param(
+            "steps",
+            ["import sys", "sys.stderr.write('steps broke\\n')", "sys.exit(3)"],
+            30,
+            ["the steps driver exited 3", "steps broke"],
+            id="the steps driver is named as the steps driver",
+        ),
     ],
 )
-def test_run_driver_failures_are_named(tmp_path, lines, timeout, words):
+def test_run_driver_failures_are_named(tmp_path, name, lines, timeout, words):
     command = _script(tmp_path, *lines)
     started = time.monotonic()
 
     with pytest.raises(RecordingError) as caught:
-        run_driver(command, _request(tmp_path), tmp_path, dict(os.environ), timeout=timeout)
+        run_driver(name, command, _request(tmp_path), tmp_path, dict(os.environ), timeout=timeout)
 
     assert [word for word in words if word not in str(caught.value)] == []
     assert time.monotonic() - started < 10
@@ -500,6 +547,20 @@ def test_main_refuses_an_unknown_seam(capsys):
     assert "unknown seam: nope; known: launcher" in capsys.readouterr().err
 
 
+def test_each_seam_has_its_timeout(tmp_path, faked_seam, monkeypatch, capsys):
+    assert SEAMS["launcher"].timeout == DRIVER_TIMEOUT
+    _script(tmp_path, "import time", "time.sleep(30)")
+    seam = seam_recorder.SEAMS["launcher"]
+    monkeypatch.setattr(seam_recorder, "SEAMS", {"launcher": Seam(seam.driver, seam.cases, seam.failures, timeout=1)})
+    started = time.monotonic()
+
+    code = main([], {})
+
+    assert code == 1
+    assert "launcher: the launcher driver did not finish within 1 seconds" in capsys.readouterr().err
+    assert time.monotonic() - started < 10
+
+
 def test_main_without_the_pin_names_the_variable(capsys):
     code = main([], {})
 
EOF_PATCH
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_seam_recorder.py -q`
Expected: collection error `ImportError: cannot import name 'SEAM_GIT_DATE' from 'tests.scenario.seam_recorder'`.

- [ ] **Step 3: Change the recorder**

```bash
git apply <<'EOF_PATCH'
diff --git a/tests/scenario/seam_recorder.py b/tests/scenario/seam_recorder.py
index c40b167..c0c2536 100644
--- a/tests/scenario/seam_recorder.py
+++ b/tests/scenario/seam_recorder.py
@@ -32,6 +32,7 @@ from tests.scenario.recorder import (
     pin_checkout,
 )
 from tests.scenario.recording import PIN_COMMIT, dump
+from tests.scenario.sandbox import GIT_VARIABLE_PREFIX, write_git_config
 
 PYTHON_TOKEN = "<python>"
 """Stands for the pin's interpreter: the driver expands it in what it is given and writes it in place of the interpreter."""
@@ -362,7 +363,10 @@ SEAM_COMMAND = f"{PIN_VARIABLE}=<a clean checkout of am at {PIN_COMMIT}> uv run
 """The one command that records seams."""
 
 DRIVER_TIMEOUT = 300
-"""Seconds one driver run may take before recording fails."""
+"""Seconds one launcher driver run may take before recording fails."""
+
+SEAM_GIT_DATE = "2026-01-01T00:00:00 +0000"
+"""The author and committer date of every commit a driver makes, so both passes make the same shas."""
 
 XDG_FOLDERS = (("XDG_DATA_HOME", "data"), ("XDG_CONFIG_HOME", "config"), ("XDG_STATE_HOME", "state"))
 """The data folders a driver run is given, each a subfolder of the pass's temporary folder."""
@@ -381,6 +385,7 @@ class Seam:
     driver: Path
     cases: list[dict]
     failures: Callable[[dict], list[str]]
+    timeout: float = DRIVER_TIMEOUT
 
 
 SEAMS: dict[str, Seam] = {
@@ -390,17 +395,31 @@ SEAMS: dict[str, Seam] = {
 
 
 def seam_environment(environ: Mapping[str, str], folder: Path) -> dict[str, str]:
-    """`environ` without `VIRTUAL_ENV` and every `AM_` variable, with `UV_SETTINGS` set and the XDG data folders inside `folder`.
+    """`environ` without `VIRTUAL_ENV`, every `AM_` and every `GIT_` variable, with `UV_SETTINGS`, the XDG data folders and git's
+    own config inside `folder`.
 
     `XDG_DATA_HOME`, `XDG_CONFIG_HOME` and `XDG_STATE_HOME` name `folder/data`, `folder/config` and `folder/state`, which
-    are created. `XDG_CACHE_HOME` and `UV_CACHE_DIR` pass through as they are.
+    are created. `GIT_CONFIG_GLOBAL` names `folder/gitconfig` (the sandbox's identity, no signing), `GIT_CONFIG_NOSYSTEM`
+    is `1`, `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE` are `SEAM_GIT_DATE`, and `TMPDIR` names `folder/scratch`, which is
+    created. `XDG_CACHE_HOME`, `UV_CACHE_DIR` and `PATH` pass through as they are.
     """
-    env = {name: value for name, value in environ.items() if name != "VIRTUAL_ENV" and not name.startswith(AM_VARIABLE_PREFIX)}
+    env = {
+        name: value
+        for name, value in environ.items()
+        if name != "VIRTUAL_ENV" and not name.startswith(AM_VARIABLE_PREFIX) and not name.startswith(GIT_VARIABLE_PREFIX)
+    }
     env.update(UV_SETTINGS)
     for name, subfolder in XDG_FOLDERS:
         path = folder / subfolder
         path.mkdir(parents=True, exist_ok=True)
         env[name] = str(path)
+    scratch = folder / "scratch"
+    scratch.mkdir(parents=True, exist_ok=True)
+    env["TMPDIR"] = str(scratch)
+    env["GIT_CONFIG_GLOBAL"] = str(write_git_config(folder / "gitconfig"))
+    env["GIT_CONFIG_NOSYSTEM"] = "1"
+    env["GIT_AUTHOR_DATE"] = SEAM_GIT_DATE
+    env["GIT_COMMITTER_DATE"] = SEAM_GIT_DATE
     return env
 
 
@@ -412,11 +431,15 @@ def driver_command(pin: Pin, driver: Path) -> list[str]:
     return [uv, "run", "--project", str(pin.folder), "python", str(driver)]
 
 
-def run_driver(command: Sequence[str], request: Path, cwd: Path, env: Mapping[str, str], timeout: float = DRIVER_TIMEOUT) -> list[dict]:
-    """Run `command` with the `request` file's path in `cwd` with `env`, in a session of its own, and return the cases it printed.
+def run_driver(
+    name: str, command: Sequence[str], request: Path, cwd: Path, env: Mapping[str, str], timeout: float = DRIVER_TIMEOUT
+) -> list[dict]:
+    """Run the seam `name`'s driver `command` with the `request` file's path in `cwd` with `env`, in a session of its own, and
+    return the cases it printed.
 
     Its stdin is empty. Past `timeout` seconds its whole process group is killed. A timeout, a non-zero exit, stdout
-    that is not one object with a `cases` list, or answers for other ids than the request's raise `RecordingError`.
+    that is not one object with a `cases` list, or answers for other ids than the request's raise `RecordingError`
+    naming `the <name> driver`.
     """
     process = subprocess.Popen(
         [*command, str(request)],
@@ -433,21 +456,21 @@ def run_driver(command: Sequence[str], request: Path, cwd: Path, env: Mapping[st
     except subprocess.TimeoutExpired as error:
         os.killpg(process.pid, signal.SIGKILL)
         process.communicate()
-        raise RecordingError(f"the launcher driver did not finish within {timeout} seconds") from error
+        raise RecordingError(f"the {name} driver did not finish within {timeout} seconds") from error
     if process.returncode != 0:
         tail = "\n".join(stderr.splitlines()[-STDERR_LINES:])
-        raise RecordingError(f"the launcher driver exited {process.returncode}: {tail}")
+        raise RecordingError(f"the {name} driver exited {process.returncode}: {tail}")
     try:
         printed = json.loads(stdout)
     except json.JSONDecodeError:
         printed = None
     cases = printed.get("cases") if isinstance(printed, dict) else None
     if not isinstance(cases, list) or not all(isinstance(case, dict) for case in cases):
-        raise RecordingError(f"the launcher driver printed no cases: {stdout[:STDOUT_CHARACTERS]}")
+        raise RecordingError(f"the {name} driver printed no cases: {stdout[:STDOUT_CHARACTERS]}")
     asked = [case["id"] for case in json.loads(request.read_text(encoding="utf-8"))["cases"]]
     answered = [case.get("id") for case in cases]
     if answered != asked:
-        raise RecordingError(f"the launcher driver answered for {answered}, asked for {asked}")
+        raise RecordingError(f"the {name} driver answered for {answered}, asked for {asked}")
     return cases
 
 
@@ -458,7 +481,7 @@ def _masked_pass(name: str, pin: Pin, environ: Mapping[str, str]) -> dict:
         request = root / "request.json"
         sent = [{key: case[key] for key in ("id", "call", "given")} for case in seam.cases]
         request.write_text(json.dumps({"work": str(root / "work"), "cases": sent}), encoding="utf-8")
-        cases = run_driver(driver_command(pin, seam.driver), request, root, seam_environment(environ, root))
+        cases = run_driver(name, driver_command(pin, seam.driver), request, root, seam_environment(environ, root), seam.timeout)
         failures = seam.failures({"cases": cases})
         if failures:
             raise RecordingError(failures[0])
EOF_PATCH
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/scenario -q && uv run ruff check tests/scenario`
Expected: all pass (no `am`, no `UNLIT_PIN_AM` needed); `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add tests/scenario/seam_recorder.py tests/scenario/test_seam_recorder.py
git commit -m "test: seam drivers run git with a private config, fixed dates and a scratch TMPDIR; each seam has its timeout"
```

### Task 3: The steps cases' builders, evaluator and empty groups

**Files:**
- Create: `tests/scenario/steps_builders.py`
- Create: `tests/scenario/steps_cases.py`
- Create: `tests/scenario/steps_cases_worktree.py`, `steps_cases_stale_base.py`, `steps_cases_verify.py`,
  `steps_cases_plan_check.py`, `steps_cases_docs_commit.py`, `steps_cases_integrate.py`, `steps_cases_rollup.py`
  (each an empty list for now)
- Test: `tests/scenario/test_seam_recorder.py`

**Interfaces:**
- Consumes: `masking.mask` (tests only).
- Produces (later tasks rely on these exact names):
  - `steps_builders`: `CASE = "<case>"`, `PYTHON = "<python>"`; `case(group, name, do, expect, checks, observe=None) -> dict`
    (id `<group>.<name>`); tokens `card(name)`, `captured(name)`; setup actions `repo`, `bare`,
    `git(cwd, *args, expect_failure=False, capture=None, raw=False)`, `capture(name, cwd, *args, raw=False)`,
    `commit(cwd, file, text, message=None)`, `write`, `write_bytes`, `mkdir`, `remove`, `symlink`, `chmod`,
    `env(**values)`, `path_prepend`, `board`, `new_card(name, title, parent=None, blocked_by=())`, `brd(*args)`,
    `status(name, value)`, `snapshot(name, path)`; call actions `call(function, runner=None, call_env=None, **args)`,
    `threads(*lists, order=None)`, `holding(lock, path, do, same_thread=False, wait=None)`; argument objects `path`,
    `tuple_of`, `encoded`, `from_hex`, `one_shot`, `namespace`, `joined`, `returned_value`; runners
    `git_runner(inner="git", record=False, answers=(), overlap=None, barrier=None)`, `REC`, `stdout_answer`,
    `error_answer`, `before_answer`, `command_runner(inner="none", params="two", record=False, answers=())`,
    `result_answer`, `raise_answer`, `FINE`, `R0`, `RE`, `read_runner(suffix, errno, message)`; paths
    `ret(index, *keys)`, `err(index, *keys)`, `obs(*keys)`; checks `check(at, op, **fields)`, `equals`, `same_as`,
    `contains`, `lacks`.
  - `steps_cases`: `STEP_GROUPS`, `STEP_FUNCTIONS`, `SETUP_KINDS`, `CALL_KINDS`, `ACTION_KINDS`, `ACTION_OPTIONS`,
    `CHECK_OPS`, `STEPS_CASES`, `ABSENT`, `action_kind(action) -> str | None`, `calls_of(actions) -> list[dict]`,
    `value_at(answer, path)`, `same(a, b) -> bool`, `holds(container, item) -> bool`, `passes(check, answer) -> bool`,
    `case_failures(case, answer) -> list[str]`, `steps_failures(value) -> list[str]`.
  - `steps_cases_<group>`: `<GROUP>_CASES: list[dict]` (`WORKTREE_CASES`, `STALE_BASE_CASES`, `VERIFY_CASES`,
    `PLAN_CHECK_CASES`, `DOCS_COMMIT_CASES`, `INTEGRATE_CASES`, `ROLLUP_CASES`).

- [ ] **Step 1: Check where the new files belong**

Run: `for f in steps_builders steps_cases steps_cases_worktree; do uv run xarch where tests/scenario/$f.py | head -2; done`
Expected: each `kind: support, scenario tier`.

- [ ] **Step 2: Write the failing tests** (well-formedness of `STEPS_CASES`, `steps_failures` on three hand-built
  cases raw and masked, each failure named, every op of `CHECK_OPS` passing and failing, `action_kind`, `calls_of`)

```bash
git apply <<'EOF_PATCH'
diff --git a/tests/scenario/test_seam_recorder.py b/tests/scenario/test_seam_recorder.py
index b028038..b32bec4 100644
--- a/tests/scenario/test_seam_recorder.py
+++ b/tests/scenario/test_seam_recorder.py
@@ -3,13 +3,16 @@
 import copy
 import json
 import os
+import re
 import sys
 import tempfile
 import time
+from pathlib import Path
 
 import pytest
 
-from tests.scenario import seam_recorder, seam_recording
+from tests.scenario import seam_recorder, seam_recording, steps_cases
+from tests.scenario.masking import mask
 from tests.scenario.recorder import DIFF_LINES, Pin, RecordingError, passes_differ
 from tests.scenario.recording import dump, load
 from tests.scenario.seam_recorder import (
@@ -27,6 +30,17 @@ from tests.scenario.seam_recorder import (
     run_driver,
     seam_environment,
 )
+from tests.scenario.steps_cases import (
+    ACTION_KINDS,
+    CHECK_OPS,
+    STEP_FUNCTIONS,
+    STEP_GROUPS,
+    STEPS_CASES,
+    action_kind,
+    calls_of,
+    passes,
+    steps_failures,
+)
 
 TIMED_OUT = {
     "direct_timeout_keeps_the_partial_log",
@@ -580,3 +594,268 @@ def test_passes_differ():
     assert differ.startswith("the two passes differ:\n")
     assert "pass 1" in differ
     assert len(differ.splitlines()) - 1 <= DIFF_LINES
+
+
+def test_steps_cases_are_well_formed():
+    ids = [case["id"] for case in STEPS_CASES]
+
+    assert len(ids) == len(set(ids))
+    for case in STEPS_CASES:
+        group, _, name = case["id"].partition(".")
+        assert group in STEP_GROUPS and group == case["call"] and name, case["id"]
+        assert set(case) == {"id", "call", "given", "expect", "checks"}, case["id"]
+        assert set(case["given"]) <= {"do", "observe"} and isinstance(case["given"]["do"], list), case["id"]
+        assert [action for action in case["given"]["do"] if action_kind(action) is None] == [], case["id"]
+        calls = calls_of(case["given"]["do"])
+        assert [action["call"] for action in calls if action["call"] not in STEP_FUNCTIONS[group]] == [], case["id"]
+        assert len(case["expect"]) == len(calls), case["id"]
+        assert [e for e in case["expect"] if e != "returned" and not re.fullmatch(r"raised:[A-Za-z]+", e)] == [], case["id"]
+        assert [check for check in case["checks"] if check["op"] not in CHECK_OPS] == [], case["id"]
+        assert [check for check in case["checks"] if check["path"][:1] not in (["returned"], ["observed"])] == [], case["id"]
+    assert sorted(ACTION_KINDS) == sorted(
+        ["repo", "bare", "git", "capture", "commit", "write", "write_bytes", "mkdir", "remove", "symlink", "chmod", "env"]
+        + ["path_prepend", "board", "card", "brd", "snapshot", "call", "threads", "holding"]
+    )
+
+
+def _toy_case(name, expect, checks):
+    return {"id": f"worktree.{name}", "call": "worktree", "given": {"do": []}, "expect": expect, "checks": checks}
+
+
+TOY_CASES = [
+    _toy_case("toy_returned", ["returned"], [{"path": ["returned", 0, "returned", "created"], "op": "equals", "value": True}]),
+    _toy_case(
+        "toy_raised", ["raised:GitError"], [{"path": ["returned", 0, "raised", "message"], "op": "contains", "value": "<case>/repo"}]
+    ),
+    _toy_case(
+        "toy_two_calls",
+        ["returned", "returned"],
+        [
+            {"path": ["observed", "trees", "<case>/wt", "sha"], "op": "same_as", "other": ["observed", "captured", "prior"]},
+            {"path": ["returned", 1, "returned", "created"], "op": "equals", "value": False},
+        ],
+    ),
+]
+"""Three hand-built cases standing in for `STEPS_CASES`: a call that returned, one that raised, and two calls."""
+
+
+TOY_SHA = "0123456789abcdef0123456789abcdef01234567"
+"""A commit the toy answers name; masked, it becomes `<sha:1>`."""
+
+TOY_ROOT = Path("/tmp/unlit-seam-steps-x")
+"""The pass folder the toy answers claim; masked, it becomes `<tmp>`."""
+
+
+def _toy_answer(name, returned, observed=None):
+    answer = {"id": f"worktree.{name}", "call": "worktree", "given": {"do": []}, "returned": returned, "raised": None}
+    return {**answer, "observed": observed or {}}
+
+
+def _toy_answers():
+    """A raw driver answer passing every toy case."""
+    error = {"type": "GitError", "message": f"fatal: {TOY_ROOT}/data is not <case>/repo", "attributes": {"exit_code": 128}}
+    observed = {"trees": {"<case>/wt": {"sha": TOY_SHA}}, "captured": {"prior": TOY_SHA}}
+    return {
+        "cases": [
+            _toy_answer("toy_returned", [{"returned": {"created": True}}]),
+            _toy_answer("toy_raised", [{"raised": error}]),
+            _toy_answer("toy_two_calls", [{"returned": {"created": True}}, {"returned": {"created": False}}], observed),
+        ]
+    }
+
+
+@pytest.fixture
+def toy_cases(monkeypatch):
+    monkeypatch.setattr(steps_cases, "STEPS_CASES", TOY_CASES)
+
+
+def test_steps_failures_accepts_the_expected_answers(toy_cases):
+    raw = _toy_answers()
+
+    assert steps_failures(raw) == []
+    assert steps_failures(mask(raw, TOY_ROOT)) == []
+
+
+def _toy(case_id):
+    return lambda value: next(case for case in value["cases"] if case["id"] == case_id)
+
+
+def _setup_failed(value):
+    _toy("worktree.toy_returned")(value).update(returned=None, raised={"type": "SetupError", "message": "1: git init failed"})
+
+
+def _returned_for_raised(value):
+    _toy("worktree.toy_raised")(value)["returned"] = [{"returned": "ok"}]
+
+
+def _wrong_error(value):
+    _toy("worktree.toy_raised")(value)["returned"][0]["raised"]["type"] = "ValueError"
+
+
+def _raised_for_returned(value):
+    _toy("worktree.toy_returned")(value)["returned"] = [{"raised": {"type": "GitError", "message": "boom", "attributes": {}}}]
+
+
+def _too_few(value):
+    _toy("worktree.toy_two_calls")(value)["returned"].pop()
+
+
+def _failing_check(value):
+    _toy("worktree.toy_two_calls")(value)["observed"]["captured"]["prior"] = "another sha"
+
+
+def _swap(value):
+    value["cases"][0], value["cases"][1] = value["cases"][1], value["cases"][0]
+
+
+def _drop(value):
+    value["cases"].pop()
+
+
+@pytest.mark.parametrize(
+    "change, start",
+    [
+        pytest.param(
+            _swap, "worktree.toy_raised: answered at position 0, where worktree.toy_returned was asked", id="ids out of order"
+        ),
+        pytest.param(_drop, "worktree.toy_two_calls: not answered", id="a missing case"),
+        pytest.param(_setup_failed, "worktree.toy_returned: setup failed: SetupError: 1: git init failed", id="a setup failure"),
+        pytest.param(
+            _returned_for_raised,
+            "worktree.toy_raised: call 0: expected raised:GitError, got returned 'ok'",
+            id="returned where raised was expected",
+        ),
+        pytest.param(
+            _raised_for_returned,
+            "worktree.toy_returned: call 0: expected returned, got raised GitError: boom",
+            id="raised where returned was expected",
+        ),
+        pytest.param(
+            _wrong_error, "worktree.toy_raised: call 0: expected raised:GitError, got raised ValueError", id="the wrong error type"
+        ),
+        pytest.param(_too_few, "worktree.toy_two_calls: 1 calls answered, expected 2", id="too few entries"),
+        pytest.param(
+            _failing_check,
+            f"worktree.toy_two_calls: check 0 (same_as at observed.trees.<case>/wt.sha): got '{TOY_SHA}'",
+            id="a failing check",
+        ),
+    ],
+)
+def test_steps_failures_names_each_failure(toy_cases, change, start):
+    value = _toy_answers()
+    change(value)
+
+    failures = steps_failures(value)
+
+    assert len(failures) >= 1, failures
+    assert failures[0].startswith(start), failures
+    assert all(line.startswith(start.split(": ", 1)[0] + ": ") for line in failures), failures
+
+
+ANSWER = {
+    "returned": [{"returned": {"created": True, "argv": ["-C", "<case>/repo", "worktree", "add", "-f"], "name": "m1/task-9"}}],
+    "observed": {
+        "captured": {"prior": "<sha:1>", "other": "<sha:2>"},
+        "trees": {"<case>/wt": {"sha": "<sha:1>", "status": ""}},
+        "all_git_calls": [["worktree", "add", "x"], ["rev-parse", "HEAD"], ["worktree", "add", "y"]],
+        "refs": [{"name": "refs/am/stale/task-1/0123abcd-<stamp>", "sha": "<sha:1>", "named_by_sha": True}],
+        "detail": "merge in progress; dirty tree; markers left",
+        "keys": {"detail": "x"},
+    },
+}
+"""A hand-built answer every op of `CHECK_OPS` is tried on."""
+
+CREATED = ["returned", 0, "returned", "created"]
+NAME = ["returned", 0, "returned", "name"]
+ARGV = ["returned", 0, "returned", "argv"]
+SHA = ["observed", "trees", "<case>/wt", "sha"]
+PRIOR = ["observed", "captured", "prior"]
+OTHER = ["observed", "captured", "other"]
+GIT_CALLS = ["observed", "all_git_calls"]
+REFS = ["observed", "refs"]
+DETAIL = ["observed", "detail"]
+
+
+def _op(path, op, **fields):
+    return {"path": path, "op": op, **fields}
+
+
+@pytest.mark.parametrize(
+    "check, passing",
+    [
+        pytest.param(_op(CREATED, "equals", value=True), True, id="equals passes"),
+        pytest.param(_op(CREATED, "equals", value=1), False, id="equals tells true from 1"),
+        pytest.param(_op(NAME, "differs", value="main"), True, id="differs passes"),
+        pytest.param(_op(NAME, "differs", value="m1/task-9"), False, id="differs fails"),
+        pytest.param(_op(SHA, "same_as", other=PRIOR), True, id="same_as passes"),
+        pytest.param(_op(SHA, "same_as", other=OTHER), False, id="same_as fails"),
+        pytest.param(_op(SHA, "same_as", other=["observed", "captured", "gone"]), False, id="same_as fails on a missing other"),
+        pytest.param(_op(PRIOR, "differs_from", other=OTHER), True, id="differs_from passes"),
+        pytest.param(_op(PRIOR, "differs_from", other=SHA), False, id="differs_from fails"),
+        pytest.param(_op(ARGV, "contains", value="add"), True, id="contains passes on a list"),
+        pytest.param(_op(NAME, "contains", value="task"), True, id="contains passes on a string"),
+        pytest.param(_op(ARGV, "contains", value="--force"), False, id="contains fails"),
+        pytest.param(_op(ARGV, "lacks", value="--force"), True, id="lacks passes"),
+        pytest.param(_op(NAME, "lacks", value="task"), False, id="lacks fails"),
+        pytest.param(_op(NAME, "starts_with", value="m1/"), True, id="starts_with passes on a string"),
+        pytest.param(_op(ARGV, "starts_with", value=["-C", "<case>/repo"]), True, id="starts_with passes on a list"),
+        pytest.param(_op(ARGV, "starts_with", value=["worktree"]), False, id="starts_with fails"),
+        pytest.param(_op(ARGV, "ends_with", value=["add", "-f"]), True, id="ends_with passes on a list"),
+        pytest.param(_op(NAME, "ends_with", value="-8"), False, id="ends_with fails"),
+        pytest.param(_op(NAME, "matches", value=r"m1/task-\d"), True, id="matches passes"),
+        pytest.param(_op(NAME, "matches", value=r"m1/task-"), False, id="matches is a full match"),
+        pytest.param(_op(GIT_CALLS, "length", value=3), True, id="length passes"),
+        pytest.param(_op(GIT_CALLS, "length", value=2), False, id="length fails"),
+        pytest.param(_op(["observed", "keys"], "keys", value=["detail"]), True, id="keys passes"),
+        pytest.param(_op(["observed", "trees", "<case>/wt"], "keys", value=["sha"]), False, id="keys fails"),
+        pytest.param(_op(GIT_CALLS, "count_containing", value=["worktree", "add"], count=2), True, id="count_containing passes"),
+        pytest.param(_op(GIT_CALLS, "count_containing", value=["worktree", "add"], count=1), False, id="count_containing fails"),
+        pytest.param(_op(GIT_CALLS, "each_lacks", value=["-f", "--force"]), True, id="each_lacks passes"),
+        pytest.param(_op(GIT_CALLS, "each_lacks", value=["HEAD"]), False, id="each_lacks fails"),
+        pytest.param(_op(REFS, "has_item", where={"named_by_sha": True}, where_same={"sha": PRIOR}), True, id="has_item passes"),
+        pytest.param(_op(REFS, "has_item", where_same={"sha": OTHER}), False, id="has_item fails"),
+        pytest.param(_op(DETAIL, "in_order", value=["merge", "dirty", "markers"]), True, id="in_order passes"),
+        pytest.param(_op(DETAIL, "in_order", value=["dirty", "merge"]), False, id="in_order fails"),
+        pytest.param(_op(["observed", "trees", "<case>/wt", "merge_head"], "absent"), True, id="absent passes"),
+        pytest.param(_op(["observed", "trees", "<case>/wt", "status"], "absent"), False, id="absent fails on an empty string"),
+        pytest.param(_op(["observed", "gone"], "equals", value=None), False, id="a missing path fails every op but absent"),
+    ],
+)
+def test_each_check_op_passes_and_fails(check, passing):
+    assert passes(check, ANSWER) is passing
+
+
+def test_every_check_op_is_tried():
+    tried = {param.values[0]["op"] for param in test_each_check_op_passes_and_fails.pytestmark[0].args[1]}
+
+    assert sorted(tried) == sorted(CHECK_OPS)
+
+
+@pytest.mark.parametrize(
+    "action, kind",
+    [
+        pytest.param({"call": "ensure", "args": {}, "env": {"PATH": "x"}}, "call", id="a call with an env option is a call"),
+        pytest.param({"env": {"PATH": "x"}}, "env", id="a lone env is an env action"),
+        pytest.param(
+            {"git": ["<case>", "rev-parse", "HEAD"], "capture": "head", "raw": True}, "git", id="a git with a capture option is a git"
+        ),
+        pytest.param({"capture": {"name": "head", "git": ["<case>", "rev-parse", "HEAD"]}}, "capture", id="a lone capture is a capture"),
+        pytest.param({"threads": [[]], "order": "sorted"}, "threads", id="threads with an order"),
+        pytest.param({"repo": "<case>/repo", "raw": True}, None, id="an option its kind does not take is no action"),
+        pytest.param({"nope": 1}, None, id="an unknown kind is no action"),
+        pytest.param(["repo"], None, id="a list is no action"),
+    ],
+)
+def test_action_kind_reads_options_that_share_a_kind_name(action, kind):
+    assert action_kind(action) == kind
+
+
+def test_calls_of_counts_calls_inside_threads_and_holding():
+    do = [
+        {"repo": "<case>/repo"},
+        {"call": "ensure", "args": {}},
+        {"threads": [[{"call": "ensure", "args": {"n": 1}}], [{"call": "ensure", "args": {"n": 2}}]]},
+        {"holding": {"lock": "git", "path": "<case>/repo", "do": [{"call": "ensure", "args": {"n": 3}}]}},
+    ]
+
+    assert [action["args"].get("n") for action in calls_of(do)] == [None, 1, 2, 3]
EOF_PATCH
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_seam_recorder.py -q`
Expected: collection error `ImportError: cannot import name 'steps_cases' from 'tests.scenario'`.

- [ ] **Step 4: Write `tests/scenario/steps_builders.py`**

```python
"""Builders for the steps seam's cases: plain-data actions, runners, observations and checks, each a small dict.

Every builder returns exactly the plain data the steps driver reads (see `seams/steps_driver.py` and the spec's B1), so
a case reads as the pin test it carries. Nothing here runs anything.
"""

CASE = "<case>"
"""Stands for the case's own folder."""

PYTHON = "<python>"
"""Stands for the pin's interpreter."""


def case(group: str, name: str, do: list[dict], expect: list[str], checks: list[dict], observe: dict | None = None) -> dict:
    """One case of the steps seam: `id` is `<group>.<name>`, `call` the group; `expect` and `checks` stay with the recorder."""
    return {"id": f"{group}.{name}", "call": group, "given": {"do": do, "observe": observe or {}}, "expect": expect, "checks": checks}


def card(name: str) -> str:
    """The token for the id of the board card made under `name`."""
    return f"<card:{name}>"


def captured(name: str) -> str:
    """The token for the text a `capture` stored under `name`."""
    return f"<captured:{name}>"


def repo(path: str) -> dict:
    """A git repository on `main` at `path` with one commit `add README.md` holding `README.md` = `base\\n`."""
    return {"repo": path}


def bare(path: str) -> dict:
    """A bare git repository on `main` at `path`."""
    return {"bare": path}


def git(cwd: str, *args: str, expect_failure: bool = False, capture: str | None = None, raw: bool = False) -> dict:
    """`git -C cwd args...`; a non-zero exit fails the case unless `expect_failure`, which needs one."""
    action: dict = {"git": [cwd, *args]}
    if expect_failure:
        action["expect_failure"] = True
    if capture is not None:
        action["capture"] = capture
    if raw:
        action["raw"] = True
    return action


def capture(name: str, cwd: str, *args: str, raw: bool = False) -> dict:
    """`git -C cwd args...`, its stdout stored under `name` (trailing newlines removed unless `raw`)."""
    spec: dict = {"name": name, "git": [cwd, *args]}
    if raw:
        spec["raw"] = True
    return {"capture": spec}


def commit(cwd: str, file: str, text: str, message: str | None = None) -> dict:
    """Write `cwd/file`, add it, commit it with `message` (default `add <file>`)."""
    spec = {"cwd": cwd, "file": file, "text": text}
    if message is not None:
        spec["message"] = message
    return {"commit": spec}


def write(path: str, text: str) -> dict:
    """Write `text` to `path`, byte-exact, parents made."""
    return {"write": {"path": path, "text": text}}


def write_bytes(path: str, hex_text: str) -> dict:
    """Write the bytes `bytes.fromhex(hex_text)` to `path`, parents made."""
    return {"write_bytes": {"path": path, "hex": hex_text}}


def mkdir(path: str) -> dict:
    """Make the folder `path`, parents made."""
    return {"mkdir": path}


def remove(path: str) -> dict:
    """Delete the file or whole tree at `path`."""
    return {"remove": path}


def symlink(link: str, target: str) -> dict:
    """Make `link` a symlink to `target`."""
    return {"symlink": {"link": link, "target": target}}


def chmod(path: str, mode: int) -> dict:
    """Set `path`'s mode to `mode`."""
    return {"chmod": {"path": path, "mode": mode}}


def env(**values: str | None) -> dict:
    """Set (or, for None, unset) these variables for the rest of the case."""
    return {"env": values}


def path_prepend(path: str) -> dict:
    """Put `path` in front of `PATH` for the rest of the case."""
    return {"path_prepend": path}


def board(path: str) -> dict:
    """`brd init` in `path`, which becomes the case's board folder."""
    return {"board": path}


def new_card(name: str, title: str, parent: str | None = None, blocked_by: tuple[str, ...] = ()) -> dict:
    """`brd add --title title [--parent <card:parent>]`, its id remembered as `name`, then one `brd block` per blocker."""
    spec: dict = {"name": name, "title": title}
    if parent is not None:
        spec["parent"] = parent
    if blocked_by:
        spec["blocked_by"] = list(blocked_by)
    return {"card": spec}


def brd(*args: str) -> dict:
    """`brd args...` in the board folder."""
    return {"brd": list(args)}


def status(name: str, value: str) -> dict:
    """`brd update <card:name> --status value`."""
    return brd("update", card(name), "--status", value)


def snapshot(name: str, path: str) -> dict:
    """Store every path under `path` (`<data>` is `XDG_DATA_HOME`) in `observed.snapshots[name]`."""
    return {"snapshot": {"name": name, "path": path}}


def call(function: str, runner: dict | None = None, call_env: dict | None = None, **args: object) -> dict:
    """Call the public `function` with `args` as keyword arguments, a runner built from `runner`, `call_env` for this call only."""
    action: dict = {"call": function, "args": args}
    if runner is not None:
        action["runner"] = runner
    if call_env is not None:
        action["env"] = call_env
    return action


def threads(*lists: list[dict], order: str | None = None) -> dict:
    """Run each list of calls in its own thread, all started together; `order="sorted"` sorts their entries."""
    action: dict = {"threads": [list(calls) for calls in lists]}
    if order is not None:
        action["order"] = order
    return action


def holding(lock: str, path: str, do: list[dict], same_thread: bool = False, wait: float | None = None) -> dict:
    """Hold the public `git` or `board` lock of `path` while `do`'s calls run."""
    spec: dict = {"lock": lock, "path": path, "do": do}
    if same_thread:
        spec["same_thread"] = True
    if wait is not None:
        spec["wait"] = wait
    return {"holding": spec}


def path(text: str) -> dict:
    """An argument built as `pathlib.Path(text)`."""
    return {"$path": text}


def tuple_of(*items: object) -> dict:
    """An argument built as a tuple."""
    return {"$tuple": list(items)}


def encoded(text: str) -> dict:
    """An argument built as `text.encode()`."""
    return {"$bytes": text}


def from_hex(text: str) -> dict:
    """An argument built as `bytes.fromhex(text)`."""
    return {"$hex": text}


def one_shot(*items: object) -> dict:
    """An argument built as a one-shot iterator over `items`."""
    return {"$iter": list(items)}


def namespace(**attributes: object) -> dict:
    """An argument built as a `types.SimpleNamespace` with these attributes."""
    return {"$object": attributes}


def joined(*parts: str) -> dict:
    """An argument built as the parts concatenated."""
    return {"$join": list(parts)}


def returned_value(index: int) -> dict:
    """An argument built as the value call `index` of this case returned."""
    return {"$returned": index}


def git_runner(inner: str = "git", record: bool = False, answers: tuple[dict, ...] = (), overlap: dict | None = None,
               barrier: dict | None = None) -> dict:
    """A git runner: scripted `answers` first, then `inner` (`git` runs the real one, `empty` returns '')."""
    spec: dict = {"inner": inner}
    if record:
        spec["record"] = True
    if answers:
        spec["answers"] = list(answers)
    if overlap is not None:
        spec["overlap"] = overlap
    if barrier is not None:
        spec["barrier"] = barrier
    return spec


REC = git_runner(record=True)
"""The real git runner, recording every argv."""


def stdout_answer(when: list[str], stdout: str) -> dict:
    """A git answer: an argv holding every `when` token returns `stdout`."""
    return {"when": when, "stdout": stdout}


def error_answer(when: list[str], message: str, exit_code: int | None) -> dict:
    """A git answer: an argv holding every `when` token raises `GitError(message, exit_code=exit_code)`."""
    return {"when": when, "error": {"message": message, "exit_code": exit_code}}


def before_answer(when: list[str], actions: list[dict]) -> dict:
    """A git answer: before an argv holding every `when` token runs for real, run these setup actions."""
    return {"when": when, "before": actions}


def command_runner(inner: str = "none", params: str = "two", record: bool = False, answers: tuple[dict, ...] = ()) -> dict:
    """A command runner for `run_suite`: `params` `two` (argv, cwd) or `env` (argv, cwd, env=None)."""
    spec: dict = {"inner": inner, "params": params}
    if record:
        spec["record"] = True
    if answers:
        spec["answers"] = list(answers)
    return spec


def result_answer(when: list[str], exit_code: int, stdout: str, stderr: str) -> dict:
    """A command answer: an argv holding every `when` token returns this `CommandResult`."""
    return {"when": when, "exit_code": exit_code, "stdout": stdout, "stderr": stderr}


def raise_answer(when: list[str], error: str) -> dict:
    """A command answer: an argv holding every `when` token raises `error` (`FileNotFoundError`, `PermissionError`, ...)."""
    return {"when": when, "raise": error}


FINE = result_answer([], 0, "fine\n", "")
"""Every command passes, printing `fine`."""

R0 = command_runner(record=True, answers=(FINE,))
"""A recording two-parameter runner under which every command passes."""

RE = command_runner(params="env", record=True, answers=(FINE,))
"""A recording runner taking an `env` overlay, under which every command passes."""


def read_runner(suffix: str, errno: int, message: str) -> dict:
    """A plan reader: a path ending in `suffix` raises `PermissionError(errno, message)`, others are read."""
    raised = {"type": "PermissionError", "errno": errno, "message": message}
    return {"inner": "read_file", "answers": [{"when_suffix": suffix, "raise": raised}]}


def ret(index: int, *keys: object) -> list:
    """The path to what call `index` returned, then `keys`."""
    return ["returned", index, "returned", *keys]


def err(index: int, *keys: object) -> list:
    """The path to what call `index` raised, then `keys` (`type`, `message`, `attributes`)."""
    return ["returned", index, "raised", *keys]


def obs(*keys: object) -> list:
    """The path into `observed`."""
    return ["observed", *keys]


def check(at: list, op: str, **fields: object) -> dict:
    """One check: `op` (one of `CHECK_OPS`) on the value at `at`, with its `value`, `other`, `count`, `where` or `where_same`."""
    return {"path": at, "op": op, **fields}


def equals(at: list, value: object) -> dict:
    """The value at `at` equals `value`."""
    return check(at, "equals", value=value)


def same_as(at: list, other: list) -> dict:
    """The value at `at` equals the value at `other`."""
    return check(at, "same_as", other=other)


def contains(at: list, value: object) -> dict:
    """The string at `at` holds `value`, or the list holds the element."""
    return check(at, "contains", value=value)


def lacks(at: list, value: object) -> dict:
    """The string at `at` does not hold `value`, or the list does not hold the element."""
    return check(at, "lacks", value=value)
```

- [ ] **Step 5: Write `tests/scenario/steps_cases.py`**

```python
"""The steps seam's cases, one per test of `am`'s `tests/steps/` (but `test_reducers.py`), and the checks their answers pass.

`STEPS_CASES` is sent to the steps driver without `expect` and `checks`, which stay here; `steps_failures` reads a
driver answer, raw or masked as committed, against them.
"""

import json
import re

from tests.scenario.steps_cases_docs_commit import DOCS_COMMIT_CASES
from tests.scenario.steps_cases_integrate import INTEGRATE_CASES
from tests.scenario.steps_cases_plan_check import PLAN_CHECK_CASES
from tests.scenario.steps_cases_rollup import ROLLUP_CASES
from tests.scenario.steps_cases_stale_base import STALE_BASE_CASES
from tests.scenario.steps_cases_verify import VERIFY_CASES
from tests.scenario.steps_cases_worktree import WORKTREE_CASES

STEP_GROUPS = ("worktree", "stale_base", "verify", "plan_check", "docs_commit", "integrate", "rollup")
"""The groups of the steps seam, in the order their cases run; a case's `call` is its group."""

STEP_FUNCTIONS: dict[str, tuple[str, ...]] = {
    "worktree": ("ensure", "run_git", "fast_forward_base", "worktree_paths", "branch_exists"),
    "stale_base": (
        "ensure",
        "run_git",
        "fast_forward_base",
        "worktree_paths",
        "branch_exists",
        "commit_documents",
        "plan_hash",
        "with_trailer",
    ),
    "verify": ("run_suite", "run_command", "last_line", "plain_text", "command_diagnostic", "exit_label"),
    "plan_check": ("find_validated_plan", "has_validated_plan", "mark_validated", "matches_card", "pick_plan"),
    "docs_commit": ("commit_documents", "plan_hash", "with_trailer"),
    "integrate": ("merge_tip", "measure_merge", "merge_completed_gate"),
    "rollup": ("set_status", "stored_status", "rollup_status"),
}
"""The public functions each group's calls may name."""

SETUP_KINDS = frozenset(
    {"repo", "bare", "git", "capture", "commit", "write", "write_bytes", "mkdir", "remove", "symlink", "chmod", "env", "path_prepend"}
    | {"board", "card", "brd", "snapshot"}
)
"""The action kinds that build or look at a case's state."""

CALL_KINDS = frozenset({"call", "threads", "holding"})
"""The action kinds that call `am`."""

ACTION_KINDS = SETUP_KINDS | CALL_KINDS
"""Every action kind the steps driver runs."""

ACTION_OPTIONS: dict[str, frozenset[str]] = {
    "git": frozenset({"expect_failure", "capture", "raw"}),
    "call": frozenset({"args", "runner", "env"}),
    "threads": frozenset({"order"}),
}
"""The keys an action may hold beside its kind; some are kinds' names too (`env`, `capture`)."""

CHECK_OPS = (
    "equals",
    "differs",
    "same_as",
    "differs_from",
    "contains",
    "lacks",
    "starts_with",
    "ends_with",
    "matches",
    "length",
    "keys",
    "count_containing",
    "each_lacks",
    "has_item",
    "in_order",
    "absent",
)
"""Every op a check may use."""

STEPS_CASES: list[dict] = [
    *WORKTREE_CASES,
    *STALE_BASE_CASES,
    *VERIFY_CASES,
    *PLAN_CHECK_CASES,
    *DOCS_COMMIT_CASES,
    *INTEGRATE_CASES,
    *ROLLUP_CASES,
]
"""Every case of the steps seam, in the order the driver runs them; `expect` and `checks` are never sent or recorded."""

def action_kind(action: object) -> str | None:
    """The kind of `action`, as the steps driver reads it: its one key that names a kind and allows every other key as an
    option; None when there is none."""
    if not isinstance(action, dict):
        return None
    for kind in action:
        if kind in ACTION_KINDS and set(action) - {kind} <= ACTION_OPTIONS.get(kind, frozenset()):
            return kind
    return None


def calls_of(actions: list[dict]) -> list[dict]:
    """Every `call` action of `actions`, those inside `threads` and `holding` included, in `do` order."""
    found: list[dict] = []
    for action in actions:
        kind = action_kind(action)
        if kind == "call":
            found.append(action)
        elif kind == "threads":
            for calls in action["threads"]:
                found += calls_of(calls)
        elif kind == "holding":
            found += calls_of(action["holding"]["do"])
    return found


ABSENT = object()
"""What `value_at` gives for a path that does not exist."""


def value_at(answer: object, path: list) -> object:
    """The value at `path` (keys and indexes) in `answer`, or `ABSENT`."""
    value = answer
    for step in path:
        if isinstance(value, dict) and isinstance(step, str) and step in value:
            value = value[step]
        elif isinstance(value, list) and type(step) is int and -len(value) <= step < len(value):
            value = value[step]
        else:
            return ABSENT
    return value


def same(first: object, second: object) -> bool:
    """Whether two plain values are equal as JSON (so `1` and `True` differ)."""
    return json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)


def holds(container: object, item: object) -> bool:
    """A string holding the substring, or a list holding an element equal to `item`."""
    if isinstance(container, str):
        return isinstance(item, str) and item in container
    if isinstance(container, list):
        return any(same(element, item) for element in container)
    return False


def _edge(value: object, expected: object, first: bool) -> bool:
    if isinstance(value, str) and isinstance(expected, str):
        return value.startswith(expected) if first else value.endswith(expected)
    if isinstance(value, list) and isinstance(expected, list) and len(expected) <= len(value):
        part = value[: len(expected)] if first else value[len(value) - len(expected) :]
        return same(part, expected)
    return False


def _has_item(value: object, check: dict, answer: dict) -> bool:
    if not isinstance(value, list):
        return False
    wanted = dict(check.get("where", {}))
    for field, other in check.get("where_same", {}).items():
        wanted[field] = value_at(answer, other)
    if any(item is ABSENT for item in wanted.values()):
        return False
    return any(isinstance(item, dict) and all(key in item and same(item[key], want) for key, want in wanted.items()) for item in value)


def _in_order(value: object, parts: list[str]) -> bool:
    if not isinstance(value, str):
        return False
    start = 0
    for part in parts:
        found = value.find(part, start)
        if found < 0:
            return False
        start = found + len(part)
    return True


def passes(check: dict, answer: dict) -> bool:
    """Whether `answer` (`{"returned": [...], "observed": {...}}`) passes `check`."""
    op, value = check["op"], value_at(answer, check["path"])
    if op == "absent":
        return value is ABSENT
    if value is ABSENT:
        return False
    expected = check.get("value")
    if op == "equals":
        return same(value, expected)
    if op == "differs":
        return not same(value, expected)
    if op in ("same_as", "differs_from"):
        other = value_at(answer, check["other"])
        return other is not ABSENT and same(value, other) == (op == "same_as")
    if op == "contains":
        return holds(value, expected)
    if op == "lacks":
        return isinstance(value, str | list) and not holds(value, expected)
    if op in ("starts_with", "ends_with"):
        return _edge(value, expected, op == "starts_with")
    if op == "matches":
        return isinstance(value, str) and re.fullmatch(expected, value) is not None
    if op == "length":
        return isinstance(value, list | dict | str) and len(value) == expected
    if op == "keys":
        return isinstance(value, dict) and sorted(value) == expected
    if op == "count_containing":
        return isinstance(value, list) and sum(all(holds(element, item) for item in expected) for element in value) == check["count"]
    if op == "each_lacks":
        return isinstance(value, list) and not any(holds(element, item) for element in value for item in expected)
    if op == "has_item":
        return _has_item(value, check, answer)
    if op == "in_order":
        return _in_order(value, expected)
    raise ValueError(f"unknown check op {op!r}")


def _shown(entry: object) -> str:
    if isinstance(entry, dict) and isinstance(entry.get("raised"), dict):
        raised = entry["raised"]
        return f"raised {raised.get('type')}: {raised.get('message')}"
    if isinstance(entry, dict) and "returned" in entry:
        return f"returned {entry['returned']!r}"
    return f"{entry!r}"


def _entry_failure(case_id: str, index: int, expect: str, entry: object) -> str | None:
    raised = entry.get("raised") if isinstance(entry, dict) else None
    if expect == "returned":
        if isinstance(entry, dict) and "returned" in entry:
            return None
        return f"{case_id}: call {index}: expected returned, got {_shown(entry)}"
    wanted = expect.removeprefix("raised:")
    if isinstance(raised, dict) and raised.get("type") == wanted:
        return None
    return f"{case_id}: call {index}: expected {expect}, got {_shown(entry)}"


def _shown_path(path: list) -> str:
    return ".".join(str(step) for step in path)


def case_failures(case: dict, answer: dict) -> list[str]:
    """Every way `answer` misses `case`'s `expect` and `checks`, one line each starting `<id>: `."""
    case_id = case["id"]
    raised = answer.get("raised")
    if raised is not None:
        return [f"{case_id}: setup failed: {raised.get('type')}: {raised.get('message')}"]
    entries = answer.get("returned")
    if not isinstance(entries, list):
        return [f"{case_id}: returned {entries!r}, not a list of calls"]
    failures = []
    if len(entries) != len(case["expect"]):
        failures.append(f"{case_id}: {len(entries)} calls answered, expected {len(case['expect'])}")
    for index, (expect, entry) in enumerate(zip(case["expect"], entries, strict=False)):
        failure = _entry_failure(case_id, index, expect, entry)
        if failure:
            failures.append(failure)
    body = {"returned": entries, "observed": answer.get("observed") or {}}
    for number, check in enumerate(case["checks"]):
        if not passes(check, body):
            got = value_at(body, check["path"])
            shown = "nothing" if got is ABSENT else repr(got)
            failures.append(f"{case_id}: check {number} ({check['op']} at {_shown_path(check['path'])}): got {shown}")
    return failures


def steps_failures(value: dict) -> list[str]:
    """Every check of `STEPS_CASES` the driver's answer `value` (`{"cases": [...]}`, raw or masked) fails; empty when it passed.

    Each line starts with the id of the case it is about. Answers for other ids, or in another order, give one line
    naming the first difference and nothing else.
    """
    answers = value["cases"]
    asked = [case["id"] for case in STEPS_CASES]
    got = [answer.get("id") for answer in answers]
    if got != asked:
        index = next((i for i, (a, b) in enumerate(zip(got, asked, strict=False)) if a != b), min(len(got), len(asked)))
        if index < len(got):
            expected = asked[index] if index < len(asked) else "no case"
            return [f"{got[index]}: answered at position {index}, where {expected} was asked"]
        return [f"{asked[index]}: not answered"]
    failures = []
    for case, answer in zip(STEPS_CASES, answers, strict=True):
        failures += case_failures(case, answer)
    return failures
```

- [ ] **Step 6: Write the seven group modules, empty for now**

```bash
for group in worktree stale_base verify plan_check docs_commit integrate rollup; do
  upper=$(echo "$group" | tr a-z A-Z)
  printf '"""The %s group of the steps seam."""\n\n%s_CASES: list[dict] = []\n"""Every %s case, in pin line order."""\n' "$group" "$upper" "$group" > "tests/scenario/steps_cases_$group.py"
done
cat tests/scenario/steps_cases_worktree.py
```

Expected output:

```python
"""The worktree group of the steps seam."""

WORKTREE_CASES: list[dict] = []
"""Every worktree case, in pin line order."""
```

- [ ] **Step 7: Run the tests to see them pass**

Run: `uv run pytest tests/scenario -q && uv run ruff check tests/scenario && uv run xarch check --strict`
Expected: all pass; `All checks passed!`; `OK: no violations` with no new `enforcement` entry.

- [ ] **Step 8: Commit**

```bash
git add tests/scenario/steps_builders.py tests/scenario/steps_cases.py tests/scenario/steps_cases_*.py tests/scenario/test_seam_recorder.py
git commit -m "test: the steps cases' builders and checks, with every check op tried on hand-built answers"
```

### Task 4: The steps driver, `steps` registered, and the worktree group recorded

**Files:**
- Create: `tests/scenario/seams/steps_driver.py`
- Modify: `tests/scenario/seam_recorder.py` (`STEPS_TIMEOUT`, `SEAMS["steps"]`)
- Modify: `tests/scenario/steps_cases_worktree.py` (the 48 worktree cases)
- Test: `tests/scenario/test_seam_recorder.py`, `tests/scenario/test_seam_recordings.py`
- Recorded: `tests/scenario/recordings/seams/steps.json`

**Interfaces:**
- Consumes: everything Task 3 produced; `seam_recorder.Seam`, `DRIVER_TIMEOUT`.
- Produces: `seam_recorder.STEPS_TIMEOUT = 1200`; `SEAMS == {"launcher": ..., "steps": Seam(<seams/steps_driver.py>,
  STEPS_CASES, steps_failures, timeout=STEPS_TIMEOUT)}`. The driver's contract is B1 (with the departure on action
  kinds): request `{"work", "cases": [{"id", "call", "given"}]}`, answer `{"cases": [{"id", "call", "given",
  "returned", "raised", "observed"}]}`. `WORKTREE_CASES` (48 cases, `worktree.worktree_paths_takes_only_the_worktree_lines`
  first).

The driver is the one file of this card that imports `agent_manager` (beside the launcher driver); no test imports it.
It needs the pin's interpreter, so it is proved only by the record command (Step 7).

- [ ] **Step 1: Check where the driver belongs**

Run: `uv run xarch where tests/scenario/seams/steps_driver.py | head -2`
Expected: `kind: support, scenario tier`.

- [ ] **Step 2: Write the failing tests** (`steps` is registered with its timeout, the unknown-seam message names
  both seams, the committed `steps.json` passes `steps_failures`, `RAW_VALUES` anchored and extended)

```bash
git apply <<'EOF_PATCH'
diff --git a/tests/scenario/test_seam_recorder.py b/tests/scenario/test_seam_recorder.py
index b32bec4..678194e 100644
--- a/tests/scenario/test_seam_recorder.py
+++ b/tests/scenario/test_seam_recorder.py
@@ -23,6 +23,7 @@ from tests.scenario.seam_recorder import (
     SEAM_GIT_DATE,
     SEAMS,
     STEP_CALLS,
+    STEPS_TIMEOUT,
     Seam,
     driver_command,
     launcher_failures,
@@ -558,11 +559,12 @@ def test_main_refuses_an_unknown_seam(capsys):
     code = main(["nope"], {"UNLIT_PIN_AM": "/nowhere"})
 
     assert code == 2
-    assert "unknown seam: nope; known: launcher" in capsys.readouterr().err
+    assert "unknown seam: nope; known: launcher, steps\n" in capsys.readouterr().err
 
 
 def test_each_seam_has_its_timeout(tmp_path, faked_seam, monkeypatch, capsys):
     assert SEAMS["launcher"].timeout == DRIVER_TIMEOUT
+    assert SEAMS["steps"].timeout == STEPS_TIMEOUT
     _script(tmp_path, "import time", "time.sleep(30)")
     seam = seam_recorder.SEAMS["launcher"]
     monkeypatch.setattr(seam_recorder, "SEAMS", {"launcher": Seam(seam.driver, seam.cases, seam.failures, timeout=1)})
diff --git a/tests/scenario/test_seam_recordings.py b/tests/scenario/test_seam_recordings.py
index 63e904c..152d11b 100644
--- a/tests/scenario/test_seam_recordings.py
+++ b/tests/scenario/test_seam_recordings.py
@@ -6,6 +6,7 @@ import pytest
 
 from tests.scenario.recording import RECORDINGS_DIR, dump, load
 from tests.scenario.seam_recorder import SEAMS, launcher_failures
 from tests.scenario.seam_recording import SEAMS_DIR, problems
+from tests.scenario.steps_cases import steps_failures
 
 SEAM_RECORDINGS = sorted(SEAMS_DIR.glob("*.json"))
@@ -30,8 +31,10 @@ RAW_VALUES = [
     ("a virtual environment's path", re.compile(r"/\.venv/")),
     ("the pass folder's name", re.compile(r"unlit-seam-")),
     ("a uuid", re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")),
-    ("a 40-hex run", re.compile(r"[0-9a-f]{40}")),
+    ("a 40-hex run", re.compile(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])")),
     ("a timed-out command's seconds", re.compile(r"timed out after \d+\.\d+ seconds")),
+    ("a stale ref's time stamp", re.compile(r"/[0-9a-f]{8}-\d{8}T\d{6}Z")),
+    ("docs_commit's scratch folder", re.compile(r"/agent-manager-docs-commit-(?!<scratch>)")),
 ]
 """What a masked seam recording never holds, outside `am`, each with the words a failure names it by."""
 
@@ -120,3 +123,7 @@ def test_no_launcher_case_is_both_recorded_and_listed():
     assert [name for name in listed if name in recorded] == []
     assert [name for name in listed if name not in LAUNCHER_NOT_RECORDED] == []
     assert sorted(listed) == sorted(LAUNCHER_NOT_RECORDED)
+
+
+def test_the_steps_recording_passes_its_checks():
+    assert steps_failures(load(SEAMS_DIR / "steps.json")) == []
EOF_PATCH
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_seam_recorder.py tests/scenario/test_seam_recordings.py -q`
Expected: collection error `ImportError: cannot import name 'STEPS_TIMEOUT' from 'tests.scenario.seam_recorder'`.

- [ ] **Step 4: Register the steps seam**

```bash
git apply <<'EOF_PATCH'
diff --git a/tests/scenario/seam_recorder.py b/tests/scenario/seam_recorder.py
index c0c2536..404f803 100644
--- a/tests/scenario/seam_recorder.py
+++ b/tests/scenario/seam_recorder.py
@@ -33,6 +33,7 @@ from tests.scenario.recorder import (
 )
 from tests.scenario.recording import PIN_COMMIT, dump
 from tests.scenario.sandbox import GIT_VARIABLE_PREFIX, write_git_config
+from tests.scenario.steps_cases import STEPS_CASES, steps_failures
 
 PYTHON_TOKEN = "<python>"
 """Stands for the pin's interpreter: the driver expands it in what it is given and writes it in place of the interpreter."""
@@ -365,6 +366,9 @@ SEAM_COMMAND = f"{PIN_VARIABLE}=<a clean checkout of am at {PIN_COMMIT}> uv run
 DRIVER_TIMEOUT = 300
 """Seconds one launcher driver run may take before recording fails."""
 
+STEPS_TIMEOUT = 1200
+"""Seconds one steps driver run may take before recording fails: it builds a few hundred repositories."""
+
 SEAM_GIT_DATE = "2026-01-01T00:00:00 +0000"
 """The author and committer date of every commit a driver makes, so both passes make the same shas."""
 
@@ -390,6 +394,7 @@ class Seam:
 
 SEAMS: dict[str, Seam] = {
     "launcher": Seam(Path(__file__).with_name("seams") / "launcher_driver.py", LAUNCHER_CASES, launcher_failures),
+    "steps": Seam(Path(__file__).with_name("seams") / "steps_driver.py", STEPS_CASES, steps_failures, timeout=STEPS_TIMEOUT),
 }
 """Every seam, by name, in the order the seam record command records them."""
 
EOF_PATCH
```

- [ ] **Step 5: Write the driver `tests/scenario/seams/steps_driver.py`**

```python
"""Builds each case's repository, board or plan folder, calls `am`'s public step functions, and prints what it saw.

Run with the pin's interpreter, never imported by a test:

    uv run --project <pin> python steps_driver.py <request.json>

The request is `{"work": <folder>, "cases": [{"id", "call", "given"}, ...]}`, where `call` is the case's group and
`given` is `{"do": [action, ...], "observe": {...}}`. Each case runs in its own folder `<work>/<id>/`. Stdout gets one
JSON document, `{"cases": [{"id", "call", "given", "returned", "raised", "observed"}, ...]}` in the request's order, with
`given` as requested, and the exit code is 0. In every string and key of an answer the case folder is written `<case>`,
this interpreter `<python>` and a board card's id `<card:NAME>`. A malformed request writes one line to stderr and exits
2 with nothing on stdout.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import types
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from agent_manager import board
from agent_manager.steps import docs_commit, integrate, plan_check, rollup, verify, worktree

PYTHON_TOKEN = "<python>"
"""Stands for this interpreter in what the driver is given and what it prints."""

CASE_TOKEN = "<case>"
"""Stands for a case's own folder in what the driver is given and what it prints."""

DATA_TOKEN = "<data>"
"""Stands for `XDG_DATA_HOME` in a `snapshot` action's path."""

CASE_KEYS = ("id", "call", "given")
"""The keys every case of a request holds."""

GROUP_MODULES: dict[str, tuple[types.ModuleType, ...]] = {
    "worktree": (worktree,),
    "stale_base": (worktree, docs_commit),
    "verify": (verify,),
    "plan_check": (plan_check,),
    "docs_commit": (docs_commit,),
    "integrate": (integrate,),
    "rollup": (rollup,),
}
"""The modules whose public functions each group may call."""

FUNCTIONS: dict[str, tuple[str, ...]] = {
    "worktree": ("ensure", "run_git", "fast_forward_base", "worktree_paths", "branch_exists"),
    "verify": ("run_suite", "run_command", "last_line", "plain_text", "command_diagnostic", "exit_label"),
    "plan_check": ("find_validated_plan", "has_validated_plan", "mark_validated", "matches_card", "pick_plan"),
    "docs_commit": ("commit_documents", "plan_hash", "with_trailer"),
    "integrate": ("merge_tip", "measure_merge", "merge_completed_gate"),
    "rollup": ("set_status", "stored_status", "rollup_status"),
}
"""The public functions of each module the driver calls, by the module's group name."""

GROUP_FUNCTIONS: dict[str, tuple[str, ...]] = {
    **{group: names for group, names in FUNCTIONS.items()},
    "stale_base": FUNCTIONS["worktree"] + FUNCTIONS["docs_commit"],
}
"""The functions each group's calls may name."""

RUNNER_PARAMETER: dict[str, str] = {
    **{name: "git_runner" for name in ("ensure", "commit_documents", "merge_tip", "measure_merge", "merge_completed_gate")},
    "fast_forward_base": "git_runner",
    "run_suite": "runner",
    "find_validated_plan": "read",
}
"""The parameter a call's `runner` is passed as, by function."""

SETUP_KINDS = (
    "repo",
    "bare",
    "git",
    "capture",
    "commit",
    "write",
    "write_bytes",
    "mkdir",
    "remove",
    "symlink",
    "chmod",
    "env",
    "path_prepend",
    "board",
    "card",
    "brd",
    "snapshot",
)
"""The action kinds that build or look at the case's state."""

CALL_KINDS = ("call", "threads", "holding")
"""The action kinds that call `am`."""

ACTION_OPTIONS: dict[str, frozenset[str]] = {
    "git": frozenset({"expect_failure", "capture", "raw"}),
    "call": frozenset({"args", "runner", "env"}),
    "threads": frozenset({"order"}),
}
"""The keys an action may hold beside its kind; some are kinds' names too (`env`, `capture`)."""


def kind_of(action: object) -> str | None:
    """The kind of `action`: its one key that names a kind and allows every other key as an option; None when there is none."""
    if not isinstance(action, dict):
        return None
    for kind in action:
        if kind in SETUP_KINDS + CALL_KINDS and set(action) - {kind} <= ACTION_OPTIONS.get(kind, frozenset()):
            return kind
    return None

THREAD_LIMIT = 120.0
"""Seconds the driver waits for a thread of a `threads` or `holding` action."""

BARRIER_WAIT = 30.0
"""Seconds a scripted git runner waits on a case barrier."""

LOCK_PROBE = 5.0
"""Seconds a `locks_free` probe waits for a lock."""

COMMAND_ERRORS: dict[str, Callable[[list[str]], OSError]] = {
    "FileNotFoundError": lambda argv: FileNotFoundError(2, "No such file or directory", argv[0]),
    "PermissionError": lambda argv: PermissionError(13, "Permission denied", argv[0]),
    "NotADirectoryError": lambda argv: NotADirectoryError(20, "Not a directory", argv[0]),
}
"""The errors a scripted command runner raises, by name."""

PLAIN = (str, int, float, bool, type(None))
"""The types an error attribute may hold to be written."""


class MalformedRequest(ValueError):
    """The request is not the documented shape, or names an unknown group, action or function."""


class SetupError(Exception):
    """A setup action failed: the case stops and is answered with this error."""


@dataclass
class Case:
    """One case's state while its actions run."""

    folder: Path
    group: str
    cards: dict[str, str] = field(default_factory=dict)
    captured: dict[str, str] = field(default_factory=dict)
    values: list[object] = field(default_factory=list)
    entries: list[dict] = field(default_factory=list)
    observed: dict = field(default_factory=dict)
    board_dir: Path | None = None
    barriers: dict[str, threading.Barrier] = field(default_factory=dict)
    overlap: dict[str, list[int]] = field(default_factory=dict)
    guard: threading.Lock = field(default_factory=threading.Lock)
    git_calls: dict[str, list[list[str]]] = field(default_factory=dict)
    command_calls: dict[str, list[dict]] = field(default_factory=dict)
    setup_failure: str | None = None

    def barrier(self, name: str, parties: int) -> threading.Barrier:
        """The case's barrier `name`, made for `parties` on first use."""
        with self.guard:
            if name not in self.barriers:
                self.barriers[name] = threading.Barrier(parties)
            return self.barriers[name]


@dataclass
class Outcome:
    """What one call gave: its raw value or error, and the git and command calls it made."""

    value: object = None
    error: BaseException | None = None
    git: list[list[str]] = field(default_factory=list)
    commands: list[dict] = field(default_factory=list)
    recorded_git: bool = False
    recorded_commands: bool = False


def expand(value: object, case: Case) -> object:
    """`value` with `<case>`, `<python>`, `<card:NAME>` and `<captured:NAME>` expanded in every string; keys kept."""
    if isinstance(value, str):
        text = value.replace(CASE_TOKEN, str(case.folder)).replace(PYTHON_TOKEN, sys.executable)
        for name, card_id in case.cards.items():
            text = text.replace(f"<card:{name}>", card_id)
        for name, captured in case.captured.items():
            text = text.replace(f"<captured:{name}>", captured)
        return text
    if isinstance(value, list):
        return [expand(item, case) for item in value]
    if isinstance(value, dict):
        return {key: expand(item, case) for key, item in value.items()}
    return value


def build(value: object, case: Case) -> object:
    """An expanded argument as a Python value: `$path`, `$tuple`, `$bytes`, `$hex`, `$iter`, `$object`, `$join`, `$returned` built."""
    if isinstance(value, list):
        return [build(item, case) for item in value]
    if not isinstance(value, dict):
        return value
    if len(value) == 1:
        ((key, item),) = value.items()
        if key == "$path":
            return Path(item)
        if key == "$tuple":
            return tuple(build(element, case) for element in item)
        if key == "$bytes":
            return item.encode()
        if key == "$hex":
            return bytes.fromhex(item)
        if key == "$iter":
            return iter([build(element, case) for element in item])
        if key == "$object":
            return types.SimpleNamespace(**{name: build(element, case) for name, element in item.items()})
        if key == "$join":
            return "".join(item)
        if key == "$returned":
            return case.values[item]
    return {key: build(item, case) for key, item in value.items()}


def substitute(text: str, case: Case) -> str:
    """`text` with the case folder, this interpreter and every card id written as their tokens."""
    for spelling in sorted({str(case.folder), str(case.folder.resolve())}, key=len, reverse=True):
        text = text.replace(spelling, CASE_TOKEN)
    text = text.replace(sys.executable, PYTHON_TOKEN)
    for name, card_id in case.cards.items():
        text = text.replace(card_id, f"<card:{name}>")
    return text


def output(value: object, case: Case) -> object:
    """`value` as plain JSON data, with `substitute` applied to every string and key."""
    if isinstance(value, str):
        return substitute(value, case)
    if isinstance(value, bool | int | float) or value is None:
        return value
    if isinstance(value, tuple):
        return {"$tuple": [output(item, case) for item in value]}
    if isinstance(value, bytes):
        return {"$hex": value.hex()}
    if isinstance(value, Path):
        return substitute(str(value), case)
    if isinstance(value, verify.CommandResult):
        return {"exit_code": value.exit_code, "stdout": output(value.stdout, case), "stderr": output(value.stderr, case)}
    if isinstance(value, list):
        return [output(item, case) for item in value]
    if isinstance(value, dict):
        return {substitute(str(key), case): output(item, case) for key, item in value.items()}
    return {"$repr": substitute(repr(value), case)}


def raised_of(error: BaseException, case: Case) -> dict:
    """The error as plain data: its type's name, its message, and its public plain-data attributes."""
    attributes = {}
    for name, item in vars(error).items():
        plain = isinstance(item, PLAIN) or (isinstance(item, list | tuple) and all(isinstance(element, PLAIN) for element in item))
        if not name.startswith("_") and plain:
            attributes[name] = output(list(item) if isinstance(item, tuple) else item, case)
    return {"type": type(error).__name__, "message": substitute(str(error), case), "attributes": attributes}


def run(argv: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run `argv` in `cwd` with the driver's environment; its stdin is empty."""
    return subprocess.run(argv, cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, env=dict(os.environ))


def checked(argv: list[str], cwd: Path, what: str) -> str:
    """`argv`'s stdout; a non-zero exit, or a missing program, raises `SetupError` naming `what`."""
    try:
        completed = run(argv, cwd)
    except OSError as error:
        raise SetupError(f"{what}: {error}") from error
    if completed.returncode != 0:
        raise SetupError(f"{what}: exit {completed.returncode}: {completed.stderr.strip() or completed.stdout.strip()}")
    return completed.stdout


def git_out(cwd: str, *args: str) -> str | None:
    """`git -C cwd args...`'s stdout, or None when it fails."""
    completed = run(["git", "-C", cwd, *args], Path("/"))
    return completed.stdout if completed.returncode == 0 else None


def write_text(path: Path, text: str) -> None:
    """Write `text` byte-exact as UTF-8, parents made."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def remove(path: Path) -> None:
    """Delete a file, a symlink or a whole tree."""
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink()


def captured_text(stdout: str, raw: bool) -> str:
    """A capture's stored text: trailing newlines removed unless `raw`."""
    return stdout if raw else stdout.rstrip("\n")


def git_action(case: Case, spec: list[str], options: dict, what: str) -> None:
    """`git -C CWD args...`, expecting failure or capturing its stdout as `options` say."""
    cwd, *args = spec
    argv = ["git", "-C", cwd, *args]
    if options.get("expect_failure"):
        if run(argv, case.folder).returncode == 0:
            raise SetupError(f"{what}: {' '.join(args)} succeeded, expected a failure")
        return
    stdout = checked(argv, case.folder, what)
    if "capture" in options:
        case.captured[options["capture"]] = captured_text(stdout, bool(options.get("raw")))
        case.observed.setdefault("captured", {})[options["capture"]] = case.captured[options["capture"]]


def board_folder(case: Case, what: str) -> Path:
    """The case's board folder; no `board` action before raises `SetupError`."""
    if case.board_dir is None:
        raise SetupError(f"{what}: no board action came before")
    return case.board_dir


def brd(case: Case, args: list[str], what: str) -> dict:
    """`brd args...` in the board folder, its JSON envelope's data."""
    stdout = checked(["brd", *args], board_folder(case, what), what)
    try:
        return json.loads(stdout)["data"]
    except (ValueError, KeyError, TypeError) as error:
        raise SetupError(f"{what}: brd printed {stdout[:200]!r}") from error


def snapshot(root: Path) -> list[str]:
    """Every path under `root`, relative and sorted, folders with a trailing `/`."""
    if not root.is_dir():
        return []
    return sorted(f"{path.relative_to(root)}{'/' if path.is_dir() else ''}" for path in root.rglob("*"))


def setup(case: Case, action: dict, what: str) -> None:
    """Run one setup action; a failure raises `SetupError`."""
    kind = kind_of(action)
    spec = action[kind]
    if kind == "repo":
        path = Path(spec)
        path.mkdir(parents=True, exist_ok=True)
        checked(["git", "init", "-q", "-b", "main", str(path)], case.folder, what)
        write_text(path / "README.md", "base\n")
        checked(["git", "-C", str(path), "add", "README.md"], case.folder, what)
        checked(["git", "-C", str(path), "commit", "-q", "-m", "add README.md"], case.folder, what)
    elif kind == "bare":
        checked(["git", "init", "-q", "--bare", "-b", "main", spec], case.folder, what)
    elif kind == "git":
        git_action(case, spec, action, what)
    elif kind == "capture":
        git_action(case, spec["git"], {"capture": spec["name"], "raw": spec.get("raw", False)}, what)
    elif kind == "commit":
        write_text(Path(spec["cwd"]) / spec["file"], spec["text"])
        checked(["git", "-C", spec["cwd"], "add", "--", spec["file"]], case.folder, what)
        checked(["git", "-C", spec["cwd"], "commit", "-q", "-m", spec.get("message", f"add {spec['file']}")], case.folder, what)
    elif kind == "write":
        write_text(Path(spec["path"]), spec["text"])
    elif kind == "write_bytes":
        Path(spec["path"]).parent.mkdir(parents=True, exist_ok=True)
        Path(spec["path"]).write_bytes(bytes.fromhex(spec["hex"]))
    elif kind == "mkdir":
        Path(spec).mkdir(parents=True, exist_ok=True)
    elif kind == "remove":
        remove(Path(spec))
    elif kind == "symlink":
        Path(spec["link"]).parent.mkdir(parents=True, exist_ok=True)
        Path(spec["link"]).symlink_to(spec["target"])
    elif kind == "chmod":
        Path(spec["path"]).chmod(spec["mode"])
    elif kind == "env":
        for name, item in spec.items():
            if item is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = item
    elif kind == "path_prepend":
        os.environ["PATH"] = f"{spec}{os.pathsep}{os.environ.get('PATH', '')}"
    elif kind == "board":
        Path(spec).mkdir(parents=True, exist_ok=True)
        case.board_dir = Path(spec)
        brd(case, ["init", "--name", "seam-board"], what)
    elif kind == "card":
        args = ["add", "--title", spec["title"]]
        if "parent" in spec:
            args += ["--parent", case.cards[spec["parent"]]]
        case.cards[spec["name"]] = brd(case, args, what)["id"]
        for blocker in spec.get("blocked_by", []):
            brd(case, ["block", case.cards[spec["name"]], "--by", case.cards[blocker]], what)
    elif kind == "brd":
        brd(case, spec, what)
    elif kind == "snapshot":
        root = Path(spec["path"].replace(DATA_TOKEN, os.environ.get("XDG_DATA_HOME", "")))
        case.observed.setdefault("snapshots", {})[spec["name"]] = snapshot(root)


def matches(when: list[str], argv: list[str]) -> bool:
    """Whether every token of `when` is an element of `argv`."""
    return all(token in argv for token in when)


def git_runner(spec: dict, case: Case, outcome: Outcome, what: str) -> Callable[[list[str]], str]:
    """A git runner built from plain data, recording into `outcome` when asked."""
    inner = worktree.run_git if spec.get("inner", "git") == "git" else (lambda argv: "")
    outcome.recorded_git = bool(spec.get("record"))
    waited: list[bool] = []

    def decide(argv: list[str]) -> str:
        for answer in spec.get("answers", []):
            if not matches(answer.get("when", []), argv):
                continue
            if "stdout" in answer:
                return answer["stdout"]
            if "error" in answer:
                raise worktree.GitError(answer["error"]["message"], argv=argv, exit_code=answer["error"]["exit_code"])
            for index, action in enumerate(answer.get("before", [])):
                try:
                    setup(case, action, f"{what}: before {index}")
                except SetupError as error:
                    case.setup_failure = str(error)
                    raise
            break
        return inner(argv)

    def overlapping(argv: list[str]) -> str:
        overlap = spec["overlap"]
        with case.guard:
            counts = case.overlap.setdefault(overlap["name"], [0, 0])
            counts[0] += 1
            counts[1] = max(counts)
        try:
            time.sleep(overlap["seconds"])
            return decide(argv)
        finally:
            with case.guard:
                counts[0] -= 1

    def runner(argv: list[str]) -> str:
        argv = list(argv)
        if outcome.recorded_git:
            outcome.git.append(argv)
        overlap = spec.get("overlap")
        stdout = overlapping(argv) if overlap and matches(overlap["when"], argv) else decide(argv)
        barrier = spec.get("barrier")
        if barrier and matches(barrier["when"], argv) and not waited:
            waited.append(True)
            try:
                case.barrier(barrier["name"], barrier["parties"]).wait(BARRIER_WAIT)
            except threading.BrokenBarrierError as error:
                case.setup_failure = f"{what}: the barrier {barrier['name']} broke"
                raise SetupError(case.setup_failure) from error
        return stdout

    return runner


ABSENT_ENV = object()
"""Marks a command runner called with two arguments."""


def command_runner(spec: dict, case: Case, outcome: Outcome, what: str) -> Callable[..., verify.CommandResult]:
    """A command runner built from plain data: strict two-parameter or with an `env` overlay."""
    outcome.recorded_commands = bool(spec.get("record"))

    def answer(argv: list[str], cwd: str, env: object) -> verify.CommandResult:
        if outcome.recorded_commands:
            outcome.commands.append({"argv": list(argv), "cwd": str(cwd), "env": "absent" if env is ABSENT_ENV else env})
        for scripted in spec.get("answers", []):
            if not matches(scripted.get("when", []), list(argv)):
                continue
            if "raise" in scripted:
                raise COMMAND_ERRORS[scripted["raise"]](list(argv))
            return verify.CommandResult(exit_code=scripted["exit_code"], stdout=scripted["stdout"], stderr=scripted["stderr"])
        if spec.get("inner") == "run_command":
            return verify.run_command(argv, cwd) if env is ABSENT_ENV or env is None else verify.run_command(argv, cwd, env=env)
        case.setup_failure = f"{what}: the command runner has no answer for {list(argv)!r}"
        raise SetupError(case.setup_failure)

    if spec.get("params") == "env":

        def with_env(argv: list[str], cwd: str, env: object = ABSENT_ENV) -> verify.CommandResult:
            return answer(argv, cwd, env)

        return with_env

    def two(argv: list[str], cwd: str) -> verify.CommandResult:
        return answer(argv, cwd, ABSENT_ENV)

    return two


def read_runner(spec: dict) -> Callable[[str], str]:
    """A plan reader built from plain data: a path ending in an answer's suffix raises, others are read."""

    def read(path: str) -> str:
        for answer in spec.get("answers", []):
            if str(path).endswith(answer["when_suffix"]):
                raised = answer["raise"]
                raise COMMAND_ERRORS_BY_TYPE[raised["type"]](raised["errno"], raised["message"])
        return plan_check.read_file(path)

    return read


COMMAND_ERRORS_BY_TYPE: dict[str, type[OSError]] = {"PermissionError": PermissionError, "FileNotFoundError": FileNotFoundError}
"""The errors a scripted plan reader raises, by name."""


def function_of(case: Case, name: str) -> Callable:
    """The public function `name` of the case's group."""
    for module in GROUP_MODULES[case.group]:
        if hasattr(module, name) and name in FUNCTIONS.get(module.__name__.rsplit(".", 1)[-1], ()):
            return getattr(module, name)
    raise MalformedRequest(f"{name} is not a function of {case.group}")


def runner_of(name: str, spec: dict, case: Case, outcome: Outcome, what: str) -> object:
    """The runner a call's `runner` spec builds, by the kind its function takes."""
    parameter = RUNNER_PARAMETER[name]
    if parameter == "git_runner":
        return git_runner(spec, case, outcome, what)
    if parameter == "runner":
        return command_runner(spec, case, outcome, what)
    return read_runner(spec)


def one_call(case: Case, action: dict, what: str) -> Outcome:
    """Run one `call` action and return what it gave; a setup failure inside it raises `SetupError`."""
    outcome = Outcome()
    name = action["call"]
    function = function_of(case, name)
    args = build(action.get("args", {}), case)
    if "runner" in action:
        args[RUNNER_PARAMETER[name]] = runner_of(name, action["runner"], case, outcome, what)
    saved = {variable: os.environ.get(variable) for variable in action.get("env", {})}
    for variable, item in action.get("env", {}).items():
        if item is None:
            os.environ.pop(variable, None)
        else:
            os.environ[variable] = item
    try:
        outcome.value = function(**args)
    except SetupError:
        raise
    except Exception as error:
        outcome.error = error
    finally:
        for variable, item in saved.items():
            if item is None:
                os.environ.pop(variable, None)
            else:
                os.environ[variable] = item
    if case.setup_failure is not None:
        raise SetupError(case.setup_failure)
    return outcome


def entry_of(outcome: Outcome, case: Case) -> dict:
    """A call's entry in `returned`: `{"returned": value}` or `{"raised": error}`."""
    if outcome.error is not None:
        return {"raised": raised_of(outcome.error, case)}
    return {"returned": output(outcome.value, case)}


def append(case: Case, outcome: Outcome, entry: dict) -> None:
    """Add a call's entry, raw value and recorded calls under the next call index."""
    index = str(len(case.entries))
    case.entries.append(entry)
    case.values.append(outcome.value)
    if outcome.recorded_git:
        case.git_calls[index] = outcome.git
    if outcome.recorded_commands:
        case.command_calls[index] = outcome.commands


def run_calls(case: Case, calls: list[dict], what: str, start: threading.Barrier | None = None) -> list[Outcome]:
    """Run `calls` in order, after waiting on `start` when given."""
    if start is not None:
        start.wait(THREAD_LIMIT)
    return [one_call(case, action, f"{what}: call {index}") for index, action in enumerate(calls)]


def in_thread(work: Callable[[], list[Outcome]]) -> tuple[threading.Thread, dict]:
    """Start `work` in a thread; the dict gets its `outcomes` or its `error`."""
    result: dict = {}

    def target() -> None:
        try:
            result["outcomes"] = work()
        except BaseException as error:
            result["error"] = error

    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    return thread, result


def collected(thread: threading.Thread, result: dict, what: str) -> list[Outcome]:
    """A finished thread's outcomes; a thread past `THREAD_LIMIT` or one that failed setup raises `SetupError`."""
    thread.join(THREAD_LIMIT)
    if thread.is_alive():
        raise SetupError(f"{what}: a thread did not finish within {THREAD_LIMIT} seconds")
    if "error" in result:
        error = result["error"]
        raise error if isinstance(error, SetupError) else SetupError(f"{what}: {error!r}")
    return result["outcomes"]


def threads(case: Case, spec: list[list[dict]], order: str | None, what: str) -> None:
    """Run each list of calls in its own thread, all started together; add their entries."""
    start = threading.Barrier(len(spec))
    started = [
        in_thread(lambda calls=calls, index=index: run_calls(case, calls, f"{what}: thread {index}", start))
        for index, calls in enumerate(spec)
    ]
    outcomes = [outcome for thread, result in started for outcome in collected(thread, result, what)]
    pairs = [(outcome, entry_of(outcome, case)) for outcome in outcomes]
    if order == "sorted":
        pairs.sort(key=lambda pair: json.dumps(pair[1], sort_keys=True))
    for outcome, entry in pairs:
        append(case, outcome, entry)


def held_lock(spec: dict) -> object:
    """The public lock a `holding` action takes."""
    if spec["lock"] == "git":
        return worktree.git_lock(spec["path"])
    return board.write_lock(Path(spec["path"]))


def holding(case: Case, spec: dict, what: str) -> None:
    """Hold a public lock while calls run in another thread (or this one); note whether they finished while it was held."""
    lock = held_lock(spec)
    lock.acquire(timeout=LOCK_PROBE)
    try:
        if spec.get("same_thread"):
            outcomes = run_calls(case, spec["do"], what)
            finished = True
        else:
            thread, result = in_thread(lambda: run_calls(case, spec["do"], what))
            thread.join(spec.get("wait", 10))
            finished = not thread.is_alive()
    finally:
        lock.release()
    if not spec.get("same_thread"):
        outcomes = collected(thread, result, what)
    case.observed.setdefault("finished", []).append(finished)
    for outcome in outcomes:
        append(case, outcome, entry_of(outcome, case))


def act(case: Case, action: dict, index: int) -> None:
    """Run one action of `do`."""
    what = str(index)
    kind = kind_of(action)
    if kind == "call":
        outcome = one_call(case, action, what)
        append(case, outcome, entry_of(outcome, case))
    elif kind == "threads":
        threads(case, action["threads"], action.get("order"), what)
    elif kind == "holding":
        holding(case, action["holding"], what)
    else:
        setup(case, action, what)


def subject_of(cwd: str, sha: str, subjects: dict[str, str]) -> str:
    """A commit's subject, read once per sha."""
    if sha not in subjects:
        subjects[sha] = (git_out(cwd, "log", "-1", "--format=%s", sha) or "").rstrip("\n")
    return subjects[sha]


def commit_of(cwd: str, sha: str, subjects: dict[str, str]) -> dict:
    """One commit as plain data, read with `git cat-file`."""
    raw = git_out(cwd, "cat-file", "commit", sha) or ""
    head, _, message = raw.partition("\n\n")
    headers = head.split("\n")
    parents = [line.split(" ", 1)[1] for line in headers if line.startswith("parent ")]
    author = next((line.split(" ", 1)[1] for line in headers if line.startswith("author ")), "")
    committer = next((line.split(" ", 1)[1] for line in headers if line.startswith("committer ")), "")
    if parents:
        changed = git_out(cwd, "diff", "--name-only", "-z", parents[0], sha) or ""
    else:
        changed = git_out(cwd, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "-z", sha) or ""
    return {
        "sha": sha,
        "message": message.rstrip("\n"),
        "parents": [subject_of(cwd, parent, subjects) for parent in parents],
        "files": sorted(name for name in changed.split("\0") if name),
        "author": author,
        "committer": committer,
        "signed": any(line.startswith("gpgsig") for line in headers),
    }


def repo_of(path: str) -> dict:
    """A repository's branches, other refs and HEAD."""
    subjects: dict[str, str] = {}
    names = (git_out(path, "for-each-ref", "--format=%(refname:short)", "refs/heads/") or "").split()
    branches = {}
    for name in names:
        shas = (git_out(path, "rev-list", "--topo-order", f"refs/heads/{name}") or "").split()
        branches[name] = [commit_of(path, sha, subjects) for sha in shas]
    refs = []
    for line in (git_out(path, "for-each-ref", "--format=%(refname)%00%(objectname)") or "").splitlines():
        name, _, sha = line.partition("\0")
        if name.startswith("refs/heads/"):
            continue
        subject = (git_out(path, "log", "-1", "--format=%s", sha) or "").rstrip("\n")
        refs.append({"name": name, "subject": subject, "sha": sha, "named_by_sha": f"/{sha[:8]}-" in name})
    head = git_out(path, "symbolic-ref", "-q", "--short", "HEAD")
    return {"branches": branches, "refs": sorted(refs, key=lambda ref: ref["name"]), "head": head.strip() if head else "detached"}


def tree_of(path: str) -> dict:
    """A worktree's branch, HEAD, raw status and merge in progress; nulls where git cannot say."""
    branch = git_out(path, "symbolic-ref", "-q", "--short", "HEAD")
    sha = git_out(path, "rev-parse", "--verify", "-q", "HEAD")
    head = git_out(path, "log", "-1", "--format=%s") if sha else None
    merge = git_out(path, "rev-parse", "--verify", "-q", "MERGE_HEAD")
    return {
        "branch": branch.strip() if branch else None,
        "head": head.rstrip("\n") if head is not None else None,
        "sha": sha.strip() if sha else None,
        "status": git_out(path, "status", "--porcelain", "--untracked-files=all"),
        "merge_head": (git_out(path, "log", "-1", "--format=%s", merge.strip()) or "").rstrip("\n") if merge else None,
    }


def worktrees_of(path: str) -> list[dict]:
    """The repository's registered worktrees, sorted by path."""
    records = []
    for block in (git_out(path, "worktree", "list", "--porcelain") or "").split("\n\n"):
        lines = [line for line in block.split("\n") if line]
        if not lines or not lines[0].startswith("worktree "):
            continue
        where = lines[0].removeprefix("worktree ")
        branch = next((line.removeprefix("branch refs/heads/") for line in lines if line.startswith("branch ")), None)
        records.append(
            {
                "path": where,
                "branch": branch,
                "detached": "detached" in lines,
                "exists": Path(where).exists(),
                "prunable": any(line.startswith("prunable") for line in lines),
            }
        )
    return sorted(records, key=lambda record: record["path"])


def reflog_of(path: str, ref: str) -> list[dict]:
    """A ref's reflog, newest first."""
    lines = (git_out(path, "log", "-g", "--format=%H%x00%gs", ref) or "").splitlines()
    return [{"sha": sha, "message": message} for sha, _, message in (line.partition("\0") for line in lines)]


def file_of(path: str) -> object:
    """A file's text, `{"hex": ...}` when it is not UTF-8, or None when it is not a file."""
    target = Path(path)
    if not target.is_file():
        return None
    data = target.read_bytes()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return {"hex": data.hex()}


def digest_of(path: str, case: Case) -> object:
    """A file's length and sha256 after the output substitutions, or None when it is absent."""
    text = file_of(path)
    if not isinstance(text, str):
        return None
    text = substitute(text, case)
    return {"length": len(text), "sha256": hashlib.sha256(text.encode()).hexdigest()}


def found(root: str, pattern: str) -> list[str]:
    """The relative paths under `root` matching the glob `pattern`, sorted."""
    return sorted(str(path.relative_to(root)) for path in Path(root).glob(pattern))


def lock_is_free(spec: dict) -> bool:
    """Whether a fresh thread takes and releases the public lock within `LOCK_PROBE` seconds."""
    answer: list[bool] = []

    def probe() -> None:
        lock = held_lock(spec)
        try:
            lock.acquire(timeout=LOCK_PROBE)
        except Exception:
            answer.append(False)
            return
        lock.release()
        answer.append(True)

    thread = threading.Thread(target=probe, daemon=True)
    thread.start()
    thread.join(LOCK_PROBE * 2)
    return bool(answer and answer[0])


def observe(case: Case, wanted: dict) -> None:
    """Fill `case.observed` with what `wanted` asks for, read after the last action."""
    seen = case.observed
    if "repos" in wanted:
        seen["repos"] = {path: repo_of(path) for path in wanted["repos"]}
    if "trees" in wanted:
        seen["trees"] = {path: tree_of(path) for path in wanted["trees"]}
    if "worktrees" in wanted:
        seen["worktrees"] = {path: worktrees_of(path) for path in wanted["worktrees"]}
    if "reflogs" in wanted:
        seen["reflogs"] = {f"{path} {ref}": reflog_of(path, ref) for path, ref in wanted["reflogs"]}
    if "files" in wanted:
        seen["files"] = {path: file_of(path) for path in wanted["files"]}
    if "digests" in wanted:
        seen["digests"] = {path: digest_of(path, case) for path in wanted["digests"]}
    if "exists" in wanted:
        seen["exists"] = {path: Path(path).exists() for path in wanted["exists"]}
    if "dirs" in wanted:
        seen["dirs"] = {path: sorted(os.listdir(path)) if Path(path).is_dir() else None for path in wanted["dirs"]}
    if "find" in wanted:
        seen["find"] = {f"{spec['root']} {spec['pattern']}": found(spec["root"], spec["pattern"]) for spec in wanted["find"]}
    if "environ" in wanted:
        seen["environ"] = {name: os.environ.get(name) for name in wanted["environ"]}
    if wanted.get("board"):
        seen["board"] = {name: brd(case, ["show", card_id], "observe board")["status"] for name, card_id in case.cards.items()}
    if "locks_free" in wanted:
        seen["locks_free"] = {f"{spec['lock']} {spec['path']}": lock_is_free(spec) for spec in wanted["locks_free"]}
    if case.git_calls:
        seen["git_calls"] = case.git_calls
        seen["all_git_calls"] = [argv for index in sorted(case.git_calls, key=int) for argv in case.git_calls[index]]
    if case.command_calls:
        seen["command_calls"] = case.command_calls
    if case.overlap:
        seen["overlap_peak"] = {name: counts[1] for name, counts in case.overlap.items()}


def run_case(request: dict, work: Path) -> dict:
    """Run one case in its own folder under `work`; what each call gave and what the case left, with `given` as requested."""
    case = Case(folder=work / request["id"], group=request["call"])
    case.folder.mkdir(parents=True)
    environment = dict(os.environ)
    given = request["given"]
    raised = None
    try:
        for index, action in enumerate(given["do"]):
            act(case, expand(action, case), index)
    except SetupError as error:
        raised = {"type": "SetupError", "message": substitute(str(error), case)}
    except Exception as error:
        raised = {"type": "SetupError", "message": substitute(f"{type(error).__name__}: {error}", case)}
    try:
        observe(case, expand(given.get("observe", {}), case))
    except Exception as error:
        raised = raised or {"type": "ObserveError", "message": substitute(f"{type(error).__name__}: {error}", case)}
    finally:
        os.environ.clear()
        os.environ.update(environment)
    returned = None if raised is not None else case.entries
    observed = output(case.observed, case)
    return {"id": request["id"], "call": request["call"], "given": given, "returned": returned, "raised": raised, "observed": observed}


def actions_problem(actions: object, group: str, where: str, calls_only: bool = False) -> str | None:
    """What is malformed about a list of actions, or None."""
    if not isinstance(actions, list):
        return f"{where} is not a list"
    for index, action in enumerate(actions):
        here = f"{where}[{index}]"
        kind = kind_of(action)
        if kind is None:
            return f"{here} is not an action of a known kind with only its own options"
        if calls_only and kind != "call":
            return f"{here} is a {kind}, where only calls may stand"
        if kind == "call" and action["call"] not in GROUP_FUNCTIONS[group]:
            return f"{here} calls {action['call']!r}, not a function of {group}"
        if kind == "threads":
            if not isinstance(action["threads"], list) or not action["threads"]:
                return f"{here} holds no thread"
            for number, calls in enumerate(action["threads"]):
                problem = actions_problem(calls, group, f"{here}.threads[{number}]", calls_only=True)
                if problem:
                    return problem
        if kind == "holding":
            spec = action["holding"]
            if not isinstance(spec, dict) or spec.get("lock") not in ("git", "board"):
                return f"{here} holds neither the git nor the board lock"
            problem = actions_problem(spec.get("do"), group, f"{here}.holding.do", calls_only=True)
            if problem:
                return problem
    return None


def read_request(path: Path) -> tuple[Path, list[dict]]:
    """The request's resolved work folder and cases; anything malformed raises `MalformedRequest`."""
    try:
        request = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise MalformedRequest(f"cannot read the request {path}: {error}") from error
    if not isinstance(request, dict) or not isinstance(request.get("work"), str) or not isinstance(request.get("cases"), list):
        raise MalformedRequest("the request is not {'work': str, 'cases': list}")
    for index, case in enumerate(request["cases"]):
        if not isinstance(case, dict) or any(key not in case for key in CASE_KEYS):
            raise MalformedRequest(f"case {index} does not hold {', '.join(CASE_KEYS)}")
        if case["call"] not in GROUP_MODULES:
            raise MalformedRequest(f"case {index} ({case['id']}) has the unknown group {case['call']!r}")
        given = case["given"]
        if not isinstance(given, dict) or not isinstance(given.get("observe", {}), dict) or set(given) - {"do", "observe"}:
            raise MalformedRequest(f"case {index} ({case['id']}) has a given that is not {{'do': list, 'observe': object}}")
        problem = actions_problem(given.get("do"), case["call"], f"case {index} ({case['id']}) do")
        if problem:
            raise MalformedRequest(problem)
    Path(request["work"]).mkdir(parents=True, exist_ok=True)
    return Path(request["work"]).resolve(), request["cases"]


def main(argv: list[str]) -> int:
    """Run the request named by `argv[0]` and print the answer; 0, or 2 with one line on stderr for a malformed request."""
    if len(argv) != 1:
        sys.stderr.write("usage: steps_driver.py <request.json>\n")
        return 2
    try:
        work, cases = read_request(Path(argv[0]))
    except MalformedRequest as error:
        sys.stderr.write(f"{error}\n")
        return 2
    answers = [run_case(case, work) for case in cases]
    sys.stdout.write(json.dumps({"cases": answers}) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

- [ ] **Step 6: Write the worktree cases** — replace `tests/scenario/steps_cases_worktree.py` with:

```python
"""The worktree group of the steps seam: one case per test of `am`'s `tests/steps/test_worktree.py` it can carry."""

from tests.scenario.steps_builders import (
    CASE,
    REC,
    bare,
    call,
    capture,
    case,
    check,
    commit,
    contains,
    equals,
    err,
    git,
    git_runner,
    holding,
    joined,
    mkdir,
    obs,
    remove,
    repo,
    ret,
    same_as,
    stdout_answer,
    threads,
    write,
)

R = f"{CASE}/repo"
"""The case's repository."""

W = f"{CASE}/wt"
"""The case's worktree."""

PRIOR = "work from before the rm -rf\n"
"""The text `RMRF` commits in `prior.txt`."""

KILLED = "work from a killed run\n"
"""The text a staging worktree commits in `prior.txt`."""


def E(**changes: object) -> dict:
    """`ensure(branch="m1/task-9", base="main", worktree=W, repo_dir=R)` with the named arguments (and `runner`) changed."""
    args: dict = {"branch": "m1/task-9", "base": "main", "worktree": W, "repo_dir": R}
    runner = changes.pop("runner", None)
    args.update(changes)
    return call("ensure", runner=runner, **args)


def lane(branch: str, worktree: str, runner: dict | None = None, repo_dir: str = R) -> dict:
    """`ensure` of `branch` at `worktree` from `main` in `repo_dir`."""
    return E(branch=branch, worktree=worktree, repo_dir=repo_dir, runner=runner)


def RMRF(branch: str) -> list[dict]:
    """`ensure` `branch` at W, commit `prior.txt` on it, capture its HEAD as `prior`, then delete W."""
    return [E(branch=branch), commit(W, "prior.txt", PRIOR), capture("prior", W, "rev-parse", "HEAD"), remove(W)]


def staged(branch: str) -> list[dict]:
    """A staging worktree cutting `branch`, a commit of `prior.txt` on it (HEAD captured as `prior`), then the worktree removed."""
    staging = f"{CASE}/staging-wt"
    return [
        git(R, "worktree", "add", staging, "-b", branch),
        commit(staging, "prior.txt", KILLED),
        capture("prior", staging, "rev-parse", "HEAD"),
        git(R, "worktree", "remove", staging),
    ]


FORBIDDEN = [
    check(obs("all_git_calls"), "each_lacks", value=["reset", "clean", "commit", "push", "prune"]),
    check(obs("all_git_calls"), "count_containing", value=["checkout", "-f"], count=0),
    check(obs("all_git_calls"), "count_containing", value=["worktree", "remove"], count=0),
]
"""No recorded git call resets, cleans, commits, pushes, prunes, force-checks-out or removes a worktree."""

NO_FORCE = check(obs("all_git_calls"), "each_lacks", value=["-f", "--force"])
"""No recorded git call carries `-f` or `--force`."""

ADD = ["worktree", "add"]
"""The tokens of a `worktree add` argv."""

LOCK_FREE = {"locks_free": [{"lock": "git", "path": R}]}
"""The observation of R's git lock."""


def lock_free() -> dict:
    """R's git lock is free."""
    return equals(obs("locks_free", f"git {R}"), True)


def added(at: list, argv: list[str]) -> list[dict]:
    """The calls at `at` hold exactly one `worktree add`, equal to `argv`."""
    return [check(at, "count_containing", value=ADD, count=1), contains(at, argv)]


def not_prunable(count: int) -> list[dict]:
    """R has `count` registered worktrees, none prunable."""
    return [check(obs("worktrees", R), "length", value=count)] + [equals(obs("worktrees", R, i, "prunable"), False) for i in range(count)]


def outcome(branch_existed: bool, worktree_existed: bool, created: bool, commit_count: int, worktree: str = W,
            branch: str = "m1/task-9") -> dict:
    """The dict `ensure` returns."""
    return {"branch": branch, "worktree": worktree, "branch_existed": branch_existed, "worktree_existed": worktree_existed,
            "created": created, "commit_count": commit_count}


BAD_ARGUMENTS = [
    ("empty_branch", {"branch": ""}, "branch"),
    ("blank_branch", {"branch": "   "}, "branch"),
    ("empty_base", {"base": ""}, "base"),
    ("blank_base", {"base": "   "}, "base"),
    ("relative_worktree", {"worktree": "relative/wt"}, "worktree"),
    ("empty_worktree", {"worktree": ""}, "worktree"),
    ("relative_repo_dir", {"repo_dir": "relative/repo"}, "repo_dir"),
    ("empty_repo_dir", {"repo_dir": ""}, "repo_dir"),
    ("none_branch", {"branch": None}, "branch"),
    ("none_base", {"base": None}, "base"),
    ("none_worktree", {"worktree": None}, "worktree"),
    ("non_path_repo_dir", {"repo_dir": 42}, "repo_dir"),
]
"""The pin's parametrize rows of bad `ensure` arguments: id, override, the field the error names."""


def bad_arguments(name: str, override: dict, field: str) -> dict:
    """The case of one bad-arguments row."""
    args = {"branch": "m1/task-9", "base": "main", "worktree": "/abs/wt", "repo_dir": "/abs/repo", **override}
    return case(
        "worktree", f"bad_arguments_{name}",
        [call("ensure", runner=git_runner(inner="empty", record=True), **args)],
        ["raised:ValueError"],
        [contains(err(0, "message"), field), check(obs("git_calls", "0"), "length", value=0)],
    )


PORCELAIN = joined(
    "worktree /abs/repo\nHEAD ", "1" * 20, "1" * 20, "\nbranch refs/heads/main\n\n",
    "worktree /abs/wt\nHEAD ", "2" * 20, "2" * 20, "\nbranch refs/heads/m1/task-9\n",
)
"""The pin's `git worktree list --porcelain` text, its 40-digit HEADs split so no mask rewrites them."""

LANES = range(8)
"""The eight parallel lanes."""

OVERLAP = git_runner(overlap={"when": ADD, "seconds": 0.05, "name": "add"})
"""The real runner, measuring how many `worktree add`s run at once."""


def after_reads(record: bool = False) -> dict:
    """The real runner, both threads meeting after their first `--verify` read."""
    return git_runner(record=record, barrier={"when": ["--verify"], "name": "after_reads", "parties": 2})


WORKTREE_CASES: list[dict] = [
    case("worktree", "worktree_paths_takes_only_the_worktree_lines", [call("worktree_paths", porcelain=PORCELAIN)],
         ["returned"], [equals(ret(0), ["/abs/repo", "/abs/wt"])]),
    case("worktree", "worktree_paths_of_empty_output_is_empty", [call("worktree_paths", porcelain="")],
         ["returned"], [equals(ret(0), [])]),
    case("worktree", "branch_exists_matches_a_whole_line_never_a_prefix",
         [call("branch_exists", ref_list="main\nm1/task-9\n", branch="m1/task-9"),
          call("branch_exists", ref_list="main\nm1/task-9\n", branch="m1/task-")],
         ["returned", "returned"], [equals(ret(0), True), equals(ret(1), False)]),
    case("worktree", "branch_exists_ignores_blank_and_padded_lines",
         [call("branch_exists", ref_list="main\n\n  m1/task-9  \n", branch="m1/task-9"),
          call("branch_exists", ref_list="main\n\n\n", branch="")],
         ["returned", "returned"], [equals(ret(0), True), equals(ret(1), False)]),
    case("worktree", "run_git_returns_stdout", [repo(R), call("run_git", argv=["-C", R, "rev-parse", "--abbrev-ref", "HEAD"])],
         ["returned"], [equals(ret(0), "main\n")]),
    case("worktree", "run_git_raises_git_error_carrying_argv_and_exit_code",
         [call("run_git", argv=["-C", CASE, "rev-parse", "--verify", "origin/nope"])],
         ["raised:GitError"],
         [equals(err(0, "attributes", "argv"), ["-C", CASE, "rev-parse", "--verify", "origin/nope"]),
          check(err(0, "attributes", "exit_code"), "differs", value=0), check(err(0, "attributes", "exit_code"), "differs", value=None)]),
    case("worktree", "a_missing_git_executable_becomes_a_git_error",
         [mkdir(f"{CASE}/no-git"), call("run_git", call_env={"PATH": f"{CASE}/no-git"}, argv=["-C", CASE, "rev-parse", "HEAD"])],
         ["raised:GitError"],
         [equals(err(0, "attributes", "argv"), ["-C", CASE, "rev-parse", "HEAD"]), equals(err(0, "attributes", "exit_code"), None),
          contains(err(0, "message"), "could not run git")]),
    *[bad_arguments(*row) for row in BAD_ARGUMENTS],
    case("worktree", "a_fresh_branch_and_missing_worktree_is_created", [repo(R), E()], ["returned"],
         [equals(obs("exists", W), True), equals(ret(0), outcome(False, False, True, 0)), equals(obs("trees", W, "branch"), "m1/task-9")],
         observe={"trees": [W], "exists": [W]}),
    case("worktree", "a_directory_that_is_not_a_registered_worktree_propagates_gits_failure",
         [repo(R), write(f"{W}/stray.txt", "not a worktree\n"), E()], ["raised:GitError"],
         [contains(err(0, "attributes", "argv"), "worktree"), contains(err(0, "attributes", "argv"), "add")]),
    case("worktree", "an_exact_branch_match_is_required_before_checking_out",
         [repo(R), git(R, "branch", "m1/task-9"), E(branch="m1/task-")], ["returned"],
         [equals(ret(0, "branch_existed"), False), equals(ret(0, "created"), True), equals(obs("trees", W, "branch"), "m1/task-")],
         observe={"trees": [W]}),
    case("worktree", "a_second_identical_call_is_a_no_op", [repo(R), E(), capture("before", W, "rev-parse", "HEAD"), E()],
         ["returned", "returned"],
         [equals(ret(1, "branch_existed"), True), equals(ret(1, "worktree_existed"), True), equals(ret(1, "created"), False),
          same_as(obs("trees", W, "sha"), obs("captured", "before"))],
         observe={"trees": [W]}),
    case("worktree", "an_existing_worktree_add_is_never_attempted_a_second_time", [repo(R), E(), E(runner=REC)],
         ["returned", "returned"], [check(obs("git_calls", "1"), "each_lacks", value=["add"])]),
    case("worktree", "uncommitted_local_changes_survive_untouched",
         [repo(R), E(), write(f"{W}/README.md", "edited by a killed run\n"), write(f"{W}/scratch.txt", "untracked work in progress\n"),
          capture("status", W, "status", "--porcelain", "--untracked-files=all", raw=True), E()],
         ["returned", "returned"],
         [equals(obs("files", f"{W}/README.md"), "edited by a killed run\n"),
          equals(obs("files", f"{W}/scratch.txt"), "untracked work in progress\n"),
          same_as(obs("trees", W, "status"), obs("captured", "status"))],
         observe={"trees": [W], "files": [f"{W}/README.md", f"{W}/scratch.txt"]}),
    case("worktree", "a_non_normalized_worktree_path_still_counts_as_existing", [repo(R), E(), E(worktree=f"{W}/./")],
         ["returned", "returned"], [equals(ret(1, "worktree_existed"), True), equals(ret(1, "created"), False)]),
    case("worktree", "a_sibling_worktree_at_another_path_does_not_count_as_this_one",
         [repo(R), git(R, "worktree", "add", f"{CASE}/sibling-wt", "-b", "m1/task-8"), E()], ["returned"],
         [equals(ret(0, "worktree_existed"), False), equals(ret(0, "created"), True), equals(obs("exists", f"{CASE}/sibling-wt"), True)],
         observe={"exists": [f"{CASE}/sibling-wt"]}),
    case("worktree", "an_existing_branchs_commits_survive_the_checkout_path", [repo(R), *staged("m1/task-9"), E()], ["returned"],
         [equals(ret(0, "branch_existed"), True), equals(ret(0, "created"), True), equals(ret(0, "commit_count"), 1),
          same_as(obs("trees", W, "sha"), obs("captured", "prior")), equals(obs("files", f"{W}/prior.txt"), KILLED)],
         observe={"trees": [W], "files": [f"{W}/prior.txt"]}),
    case("worktree", "commit_count_counts_only_the_commits_on_top_of_the_base",
         [repo(R), E(), commit(W, "one.txt", "1\n"), commit(W, "two.txt", "2\n"), E()], ["returned", "returned"],
         [equals(ret(1, "worktree_existed"), True), equals(ret(1, "created"), False), equals(ret(1, "commit_count"), 2)]),
    case("worktree", "an_unparseable_commit_count_is_zero_rather_than_a_crash",
         [repo(R), E(runner=git_runner(answers=(stdout_answer(["rev-list"], "\n"),)))], ["returned"],
         [equals(ret(0, "commit_count"), 0), equals(ret(0, "created"), True)]),
    case("worktree", "a_non_numeric_commit_count_is_zero_rather_than_a_crash",
         [repo(R), E(runner=git_runner(answers=(stdout_answer(["rev-list"], "fatal: bad revision\n"),)))], ["returned"],
         [equals(ret(0, "commit_count"), 0)]),
    case("worktree", "a_base_with_no_origin_falls_back_to_the_local_ref", [repo(R), capture("local", R, "rev-parse", "HEAD"), E()],
         ["returned"], [equals(ret(0, "created"), True), same_as(obs("trees", W, "sha"), obs("captured", "local"))],
         observe={"trees": [W]}),
    case("worktree", "origin_is_preferred_over_the_local_ref_when_it_resolves",
         [repo(R), bare(f"{CASE}/origin.git"), git(R, "remote", "add", "origin", f"{CASE}/origin.git"), git(R, "push", "origin", "main"),
          git(R, "fetch", "origin"), capture("origin", R, "rev-parse", "origin/main"), commit(R, "local-only.txt", "not pushed\n"),
          capture("local", R, "rev-parse", "HEAD"), E()],
         ["returned"],
         [check(obs("captured", "local"), "differs_from", other=obs("captured", "origin")), equals(ret(0, "created"), True),
          same_as(obs("trees", W, "sha"), obs("captured", "origin")), equals(obs("files", f"{W}/local-only.txt"), None)],
         observe={"trees": [W], "files": [f"{W}/local-only.txt"]}),
    case("worktree", "the_origin_probe_is_recorded_and_its_failure_is_not_an_error", [repo(R), E(runner=REC)], ["returned"],
         [check(obs("git_calls", "0", 2), "ends_with", value=["rev-parse", "--verify", "--quiet", "origin/main"]),
          equals(ret(0, "created"), True)]),
    case("worktree", "no_forbidden_git_operation_runs_on_any_path",
         [repo(R), *staged("m1/task-8"), lane("m1/task-9", f"{CASE}/wt-9", REC), lane("m1/task-8", f"{CASE}/wt-8", REC),
          lane("m1/task-8", f"{CASE}/wt-8", REC)],
         ["returned"] * 3,
         [equals(ret(0, "created"), True), equals(ret(1, "branch_existed"), True), equals(ret(2, "created"), False), *FORBIDDEN,
          equals(obs("files", f"{CASE}/wt-8/prior.txt"), KILLED), check(obs("all_git_calls"), "count_containing", value=ADD, count=2),
          NO_FORCE],
         observe={"files": [f"{CASE}/wt-8/prior.txt"]}),
    case("worktree", "eight_distinct_lanes_in_parallel_all_succeed",
         [repo(R), threads(*[[lane(f"m4/lane-{i}", f"{CASE}/wt-{i}", OVERLAP)] for i in LANES]), capture("main", R, "rev-parse", "main")],
         ["returned"] * 8,
         [*[equals(ret(i, "created"), True) for i in LANES], equals(obs("overlap_peak", "add"), 1),
          check(obs("worktrees", R), "length", value=9), equals(obs("find", f"{R}/.git **/*.lock"), []),
          *[equals(obs("trees", f"{CASE}/wt-{i}", "branch"), f"m4/lane-{i}") for i in LANES],
          *[same_as(obs("trees", f"{CASE}/wt-{i}", "sha"), obs("captured", "main")) for i in LANES]],
         observe={"worktrees": [R], "find": [{"root": f"{R}/.git", "pattern": "**/*.lock"}], "trees": [f"{CASE}/wt-{i}" for i in LANES]}),
    case("worktree", "two_threads_ensuring_the_same_worktree_both_succeed",
         [repo(R), threads(*[[lane("m4/same", W, after_reads())] for _ in range(2)], order="sorted")],
         ["returned"] * 2,
         [equals(ret(0, "created"), False), equals(ret(1, "created"), True), equals(ret(0, "worktree_existed"), True),
          check(obs("worktrees", R), "length", value=2), check(obs("worktrees", R), "has_item", where={"path": R}),
          check(obs("worktrees", R), "has_item", where={"path": W}), equals(obs("trees", W, "branch"), "m4/same")],
         observe={"worktrees": [R], "trees": [W]}),
    case("worktree", "a_failed_add_releases_the_repository_lock",
         [repo(R), write(f"{CASE}/stray/stray.txt", "not a worktree\n"), lane("m4/stray", f"{CASE}/stray"),
          lane("m4/after", f"{CASE}/wt-after")],
         ["raised:GitError", "returned"], [lock_free(), equals(ret(1, "created"), True)], observe=LOCK_FREE),
    case("worktree", "a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock",
         [repo(R), lane("m4/shared", f"{CASE}/wt-one"), lane("m4/shared", f"{CASE}/wt-two")],
         ["returned", "raised:GitError"], [contains(err(1, "attributes", "argv"), "add"), lock_free()], observe=LOCK_FREE),
    case("worktree", "a_different_repository_is_never_blocked_by_this_ones_lock",
         [repo(R), repo(f"{CASE}/other-repo"), holding("git", R, [lane("m4/other", f"{CASE}/wt-other", repo_dir=f"{CASE}/other-repo")])],
         ["returned"], [equals(obs("finished", 0), True), equals(ret(0, "created"), True)]),
    case("worktree", "an_existing_worktree_takes_no_lock",
         [repo(R), lane("m4/resume", f"{CASE}/wt-resume"), holding("git", R, [lane("m4/resume", f"{CASE}/wt-resume")])],
         ["returned", "returned"], [equals(obs("finished", 0), True), equals(ret(1, "created"), False)]),
    case("worktree", "a_cleanly_removed_worktree_and_branch_take_the_plain_add",
         [repo(R), E(), git(R, "worktree", "remove", W), git(R, "branch", "-D", "m1/task-9"), E(runner=REC)],
         ["returned", "returned"],
         [equals(ret(1, "branch_existed"), False), equals(ret(1, "worktree_existed"), False), equals(ret(1, "created"), True),
          *added(obs("all_git_calls"), ["-C", R, "worktree", "add", W, "-b", "m1/task-9", "main"]), NO_FORCE,
          equals(obs("exists", W), True)],
         observe={"exists": [W]}),
    case("worktree", "an_rm_rf_worktree_whose_branch_survives_is_re_added_with_its_commits",
         [repo(R), *RMRF("m1/task-9"), E(runner=REC), E(runner=REC)],
         ["returned"] * 3,
         [equals(ret(1), outcome(True, False, True, 1)), equals(obs("exists", W), True),
          same_as(obs("trees", W, "sha"), obs("captured", "prior")),
          check(obs("repos", R, "branches", "m1/task-9"), "has_item", where={"message": "add prior.txt"}),
          equals(obs("files", f"{W}/prior.txt"), PRIOR),
          *added(obs("git_calls", "1"), ["-C", R, "worktree", "add", "-f", W, "m1/task-9"]), *not_prunable(2), *FORBIDDEN,
          equals(ret(2, "worktree_existed"), True), equals(ret(2, "created"), False),
          check(obs("git_calls", "2"), "count_containing", value=ADD, count=0)],
         observe={"trees": [W], "repos": [R], "files": [f"{W}/prior.txt"], "worktrees": [R], "exists": [W]}),
    case("worktree", "an_rm_rf_worktree_whose_branch_is_also_gone_is_re_cut_from_base",
         [repo(R), *RMRF("m1/task-9"), git(R, "branch", "-D", "m1/task-9", expect_failure=True),
          git(R, "update-ref", "-d", "refs/heads/m1/task-9"), E(runner=REC), capture("head", R, "rev-parse", "HEAD")],
         ["returned"] * 2,
         [equals(ret(1), outcome(False, False, True, 0)),
          *added(obs("all_git_calls"), ["-C", R, "worktree", "add", "-f", W, "-b", "m1/task-9", "main"]),
          same_as(obs("trees", W, "sha"), obs("captured", "head")), equals(obs("files", f"{W}/prior.txt"), None),
          equals(obs("trees", W, "branch"), "m1/task-9"), *not_prunable(2), *FORBIDDEN],
         observe={"trees": [W], "files": [f"{W}/prior.txt"], "worktrees": [R]}),
    case("worktree", "two_threads_recovering_the_same_rm_rf_worktree_both_succeed",
         [repo(R), *RMRF("m4/same"), threads(*[[lane("m4/same", W, after_reads(record=True))] for _ in range(2)], order="sorted")],
         ["returned"] * 3,
         [equals(ret(1, "created"), False), equals(ret(2, "created"), True), equals(ret(1, "worktree_existed"), True),
          *added(obs("all_git_calls"), ["-C", R, "worktree", "add", "-f", W, "m4/same"]),
          same_as(obs("trees", W, "sha"), obs("captured", "prior")),
          check(obs("worktrees", R), "length", value=2), check(obs("worktrees", R), "has_item", where={"path": R}),
          check(obs("worktrees", R), "has_item", where={"path": W})],
         observe={"trees": [W], "worktrees": [R]}),
    case("worktree", "a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock",
         [repo(R), *RMRF("m4/occupied"), write(W, "someone else's file\n"), lane("m4/occupied", W)],
         ["returned", "raised:GitError"],
         [contains(err(1, "attributes", "argv"), "add"), contains(err(1, "attributes", "argv"), "-f"),
          equals(obs("files", W), "someone else's file\n"), lock_free()],
         observe={"files": [W], **LOCK_FREE}),
    case("worktree", "recovering_a_stale_worktree_leaves_every_other_worktree_registered",
         [repo(R), git(R, "worktree", "add", f"{CASE}/sibling-wt", "-b", "m1/task-8"),
          git(R, "worktree", "add", f"{CASE}/other-stale-wt", "-b", "m1/task-7"), remove(f"{CASE}/other-stale-wt"),
          *RMRF("m1/task-9"), E(runner=REC)],
         ["returned", "returned"],
         [equals(ret(1, "created"), True),
          check(obs("worktrees", R), "has_item", where={"path": f"{CASE}/sibling-wt", "exists": True}),
          check(obs("worktrees", R), "has_item", where={"path": f"{CASE}/other-stale-wt", "exists": False}),
          check(obs("worktrees", R), "has_item", where={"path": W, "exists": True}), *FORBIDDEN],
         observe={"worktrees": [R]}),
    case("worktree", "a_stale_path_never_forces_a_branch_already_live_at_another_path",
         [repo(R), *RMRF("m1/other"), git(R, "worktree", "add", f"{CASE}/live-wt", "-b", "m1/task-9"), E(runner=REC)],
         ["returned", "raised:GitError"],
         [contains(err(1, "attributes", "argv"), "add"), NO_FORCE, equals(obs("exists", W), False),
          check(obs("worktrees", R), "length", value=3), check(obs("worktrees", R), "has_item", where={"branch": "main"}),
          check(obs("worktrees", R), "has_item", where={"branch": "m1/other"}),
          check(obs("worktrees", R), "has_item", where={"branch": "m1/task-9"}), lock_free()],
         observe={"exists": [W], "worktrees": [R], **LOCK_FREE}),
]
"""Every worktree case, in the order of `test_worktree.py`."""
```

- [ ] **Step 7: Record the steps seam against the pin**

Run: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 2400 uv run python -m tests.scenario.seam_recorder steps`
Expected: `recorded steps -> .../tests/scenario/recordings/seams/steps.json`, exit 0. Then
`git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing and
`git -C /home/mtts/Code/agent-manager-pin rev-parse --short HEAD` prints `74cc2a0`.
If a case fails, the command prints `steps: <id>: ...` and writes nothing: debug it with the snippet in "How to work
through the tasks" (`GROUP = "worktree"`); never weaken a check.

- [ ] **Step 8: Run the tests to see them pass**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no skips; `All checks passed!`; `OK: no violations`, no new `enforcement` entry.

- [ ] **Step 9: Commit**

```bash
git add tests/scenario/seams/steps_driver.py tests/scenario/seam_recorder.py tests/scenario/steps_cases_worktree.py \
  tests/scenario/test_seam_recorder.py tests/scenario/test_seam_recordings.py tests/scenario/recordings/seams/steps.json
git commit -m "test: the steps driver, and the worktree step recorded as a seam

recorded: seam steps (48 worktree cases, masked, two identical passes), against am 74cc2a0"
```

### Task 5: The stale_base group recorded

**Files:**
- Modify: `tests/scenario/steps_cases_stale_base.py` (9 cases)
- Recorded: `tests/scenario/recordings/seams/steps.json`

**Interfaces:**
- Consumes: the builders of `steps_builders` (Task 3), the driver (Task 4).
- Produces: `STALE_BASE_CASES`, the stale-base cases (a stale local base fast-forwarded, a stale branch preserved under refs/am/stale/), carrying the pin's `tests/steps/test_stale_base.py` in pin line order, first
  `stale_base.a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches`. `STEPS_CASES` now holds 57 cases.

- [ ] **Step 1: Write the stale_base cases** — replace `tests/scenario/steps_cases_stale_base.py` with:

```python
"""The stale_base group of the steps seam: a stale local base and a branch left over from an older plan, in real repos."""

import hashlib

from tests.scenario.steps_builders import (
    CASE,
    bare,
    call,
    capture,
    case,
    check,
    commit,
    equals,
    git,
    mkdir,
    namespace,
    obs,
    path,
    ret,
    same_as,
    write,
)

GROUP = "stale_base"
"""The group these cases belong to."""

PLAN = "docs/superpowers/plans/p.md"
"""The plan's path inside the worktree."""

SPEC = "docs/superpowers/specs/p.md"
"""The spec's path inside the worktree."""

OLD = "11111111"
"""The Plan-Hash of an older plan."""

DIGEST = hashlib.sha256(b"plan").hexdigest()[:8]
"""The Plan-Hash of the plan text `plan`."""

L = f"{CASE}/local"
"""The local clone, behind origin by one commit."""

R = f"{CASE}/repo"
"""The repository of the stale-branch cases, on `task-1`."""

W = f"{CASE}/wt"
"""The task's worktree."""


def configured(where: str) -> list[dict]:
    """The pin test's identity and signing settings for the repository at `where`."""
    return [git(where, "config", key, value) for key, value in (("user.email", "t@e.c"), ("user.name", "t"), ("commit.gpgsign", "false"))]


def init(where: str, *args: str) -> list[dict]:
    """`git init -q -b main [args] where`, then configured as the pin test does."""
    return [git(CASE, "init", "-q", "-b", "main", *args, where), *configured(where)]


def C(cwd: str, name: str, trailer: str | None = None) -> dict:
    """Commit the file `name` holding `name`, its message `name` with a `Plan-Hash: trailer` paragraph when given."""
    return commit(cwd, name, name, name if trailer is None else f"{name}\n\nPlan-Hash: {trailer}")


def CLONE() -> list[dict]:
    """The `clone` fixture: `L` cloned from origin, then origin one commit ahead and fetched into `L`."""
    seed = f"{CASE}/seed"
    origin = f"{CASE}/origin.git"
    return [
        bare(origin),
        *configured(origin),
        mkdir(seed),
        *init(seed),
        C(seed, "a"),
        git(seed, "remote", "add", "origin", origin),
        git(seed, "push", "-q", "origin", "main"),
        git(CASE, "clone", "-q", origin, L),
        *configured(L),
        C(seed, "upstream-only"),
        git(seed, "push", "-q", "origin", "main"),
        git(L, "fetch", "-q", "origin"),
    ]


def REPO() -> list[dict]:
    """The `repo` fixture: `R` with the commit `base` on `main`, switched to a new `task-1`."""
    return [*init(R), C(R, "base"), git(R, "switch", "-q", "-c", "task-1")]


def DOCS(where: str) -> list[dict]:
    """The pin's `_documents`: the plan `plan` and the spec `spec`, written and not committed."""
    return [write(f"{where}/{PLAN}", "plan"), write(f"{where}/{SPEC}", "spec")]


def E(worktree: str = W, **flags: bool) -> dict:
    """`worktree.ensure("task-1", "main", Path(worktree), Path(L), **flags)`."""
    return call("ensure", branch="task-1", base="main", worktree=path(worktree), repo_dir=path(L), **flags)


def DC(where: str) -> dict:
    """`docs_commit.commit_documents(SimpleNamespace(title="T"), SPEC, PLAN, Path(where), "main")`."""
    return call(
        "commit_documents", card_details=namespace(title="T"), spec_path=SPEC, plan_path=PLAN, worktree=path(where), base_branch="main",
    )


def tip(where: str, branch: str, back: int = 0) -> list:
    """The path to the sha `back` commits behind `branch`'s tip in the observed repository `where`."""
    return obs("repos", where, "branches", branch, back, "sha")


def has_commit(where: str, branch: str, name: str) -> dict:
    """Branch `branch` of `where` holds the commit captured under `name`."""
    return check(obs("repos", where, "branches", branch), "has_item", where_same={"sha": obs("captured", name)})


STALE_BASE_CASES: list[dict] = [
    case(
        GROUP, "a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches",
        [*CLONE(), capture("upstream", L, "rev-parse", "origin/main"), capture("main", L, "rev-parse", "main"), E(fast_forward=True),
         capture("ahead", W, "rev-list", "--count", "main..HEAD")],
        ["returned"],
        [
            check(obs("captured", "main"), "differs_from", other=obs("captured", "upstream")),
            equals(ret(0, "base_fast_forwarded"), True),
            same_as(tip(L, "main"), obs("captured", "upstream")),
            same_as(obs("trees", W, "sha"), obs("captured", "upstream")),
            equals(obs("captured", "ahead"), "0"),
        ],
        observe={"repos": [L], "trees": [W]},
    ),
    case(
        GROUP, "a_base_that_is_not_checked_out_is_moved_by_update_ref",
        [*CLONE(), git(L, "switch", "-q", "-c", "other"), capture("upstream", L, "rev-parse", "origin/main"), E(fast_forward=True)],
        ["returned"],
        [same_as(tip(L, "main"), obs("captured", "upstream"))],
        observe={"repos": [L]},
    ),
    case(
        GROUP, "a_base_with_local_only_commits_is_never_touched",
        [*CLONE(), C(L, "local-only"), capture("mine", L, "rev-parse", "HEAD"), E(fast_forward=True)],
        ["returned"],
        [check(ret(0, "base_fast_forwarded"), "absent"), same_as(tip(L, "main"), obs("captured", "mine"))],
        observe={"repos": [L]},
    ),
    case(
        GROUP, "a_dirty_checked_out_base_is_left_alone",
        [*CLONE(), capture("before", L, "rev-parse", "main"), write(f"{L}/a", "edited"), E(fast_forward=True)],
        ["returned"],
        [
            check(ret(0, "base_fast_forwarded"), "absent"),
            same_as(tip(L, "main"), obs("captured", "before")),
            equals(obs("files", f"{L}/a"), "edited"),
        ],
        observe={"repos": [L], "files": [f"{L}/a"]},
    ),
    case(
        GROUP, "without_the_flag_the_base_never_moves",
        [*CLONE(), capture("before", L, "rev-parse", "main"), E()],
        ["returned"],
        [same_as(tip(L, "main"), obs("captured", "before"))],
        observe={"repos": [L]},
    ),
    case(
        GROUP, "a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated",
        [*REPO(), C(R, "old-work", OLD), capture("old_tip", R, "rev-parse", "HEAD"), *DOCS(R), DC(R)],
        ["returned"],
        [
            check(ret(0, "preserved_ref"), "starts_with", value="refs/am/stale/task-1/"),
            check(obs("repos", R, "refs"), "has_item", where={"named_by_sha": True},
                  where_same={"name": ret(0, "preserved_ref"), "sha": obs("captured", "old_tip")}),
            same_as(tip(R, "task-1", 1), tip(R, "main")),
            equals(obs("exists", f"{R}/old-work"), False),
            check(obs("repos", R, "branches", "task-1", 0, "message"), "ends_with", value=f"Plan-Hash: {DIGEST}"),
        ],
        observe={"repos": [R], "exists": [f"{R}/old-work"]},
    ),
    case(
        GROUP, "a_branch_with_some_commits_of_this_plan_resumes_untouched",
        [*REPO(), *DOCS(R), C(R, "old-work", OLD), C(R, "my-work", DIGEST), capture("mine", R, "rev-parse", "HEAD"), DC(R)],
        ["returned"],
        [
            check(ret(0, "preserved_ref"), "absent"),
            check(obs("trees", R, "sha"), "differs", value=""),
            equals(obs("exists", f"{R}/old-work"), True),
            equals(obs("exists", f"{R}/my-work"), True),
            has_commit(R, "task-1", "mine"),
        ],
        observe={"repos": [R], "trees": [R], "exists": [f"{R}/old-work", f"{R}/my-work"]},
    ),
    case(
        GROUP, "a_dirty_worktree_keeps_a_stale_branch_as_it_is",
        [*REPO(), C(R, "old-work", OLD), capture("old_tip", R, "rev-parse", "HEAD"), *DOCS(R), write(f"{R}/scratch.txt", "uncommitted"),
         DC(R)],
        ["returned"],
        [
            check(ret(0, "preserved_ref"), "absent"),
            equals(obs("exists", f"{R}/old-work"), True),
            has_commit(R, "task-1", "old_tip"),
            equals(obs("repos", R, "refs"), []),
        ],
        observe={"repos": [R], "exists": [f"{R}/old-work"]},
    ),
    case(
        GROUP, "a_stale_branch_is_recreated_on_the_fetched_base",
        [*CLONE(), git(L, "switch", "-q", "-c", "task-1", "main"), C(L, "old-work", OLD), *DOCS(L),
         capture("upstream", L, "rev-parse", "origin/main"), DC(L)],
        ["returned"],
        [check(ret(0, "preserved_ref"), "differs", value=None), same_as(tip(L, "task-1", 1), obs("captured", "upstream"))],
        observe={"repos": [L]},
    ),
]
"""Every stale_base case, in the order of `tests/steps/test_stale_base.py`."""
```

- [ ] **Step 2: Run the recording test to see it fail**

Run: `uv run pytest tests/scenario/test_seam_recordings.py tests/scenario/test_seam_recorder.py -q`
Expected: `test_the_steps_recording_passes_its_checks` fails with
`stale_base.a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches: not answered` (the committed recording does not hold the new cases yet); `test_steps_cases_are_well_formed`
passes.

- [ ] **Step 3: Record the steps seam against the pin**

Run: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 2400 uv run python -m tests.scenario.seam_recorder steps`
Expected: `recorded steps -> .../recordings/seams/steps.json`, exit 0; the pin still clean at `74cc2a0`
(`git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing). A failing case is printed as
`steps: <id>: ...`; debug it with the snippet in "How to work through the tasks" (`GROUP = "stale_base"`).

- [ ] **Step 4: Run the tests to see them pass**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no skips; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add tests/scenario/steps_cases_stale_base.py tests/scenario/recordings/seams/steps.json
git commit -m "test: the stale_base step recorded as a seam

recorded: seam steps (57 cases, of which 9 stale_base, masked, two identical passes), against am 74cc2a0"
```

### Task 6: The verify group recorded

**Files:**
- Modify: `tests/scenario/steps_cases_verify.py` (119 cases)
- Recorded: `tests/scenario/recordings/seams/steps.json`

**Interfaces:**
- Consumes: the builders of `steps_builders` (Task 3), the driver (Task 4).
- Produces: `VERIFY_CASES`, the verify cases (`run_suite`, `run_command` and the text helpers, with real and scripted commands), carrying the pin's `tests/steps/test_verify.py` in pin line order, first
  `verify.last_line_is_the_last_non_empty_trimmed_line`. `STEPS_CASES` now holds 176 cases.

- [ ] **Step 1: Write the verify cases** — replace `tests/scenario/steps_cases_verify.py` with:

```python
"""The verify group of the steps seam: one case per test of `am`'s `tests/steps/test_verify.py` it can carry."""

import hashlib
import shlex

from tests.scenario.steps_builders import (
    CASE,
    FINE,
    PYTHON,
    R0,
    RE,
    call,
    capture,
    case,
    check,
    chmod,
    command_runner,
    contains,
    encoded,
    env,
    equals,
    err,
    mkdir,
    obs,
    path,
    path_prepend,
    raise_answer,
    repo,
    result_answer,
    ret,
    same_as,
    snapshot,
    tuple_of,
    write,
)

C = CASE
"""The case folder, the worktree of most cases."""

L = f"{CASE}/logs"
"""The case's log folder."""

WT = f"{CASE}/wt"
"""The case's worktree folder, for the tests that make one."""

R = f"{CASE}/repo"
"""The case's repository."""

BIN = f"{CASE}/bin"
"""The folder of executables a case puts in front of `PATH`."""

NO_ARG = object()
"""Marks an argument `RS` leaves out."""

PROBE = "import json, os; print(json.dumps({k: os.environ.get(k) for k in ('AM_RUN_ID', 'AM_CARD_ID', 'AM_TEST_SENTINEL', 'PATH')}))"
"""The pin's child that prints the four variables its tests read, as JSON."""

PROBE_PATH = "/usr/bin:/bin"
"""The `PATH` a probe case sets, so the probe's answer holds no machine path."""

ONE_HEADER = r"(?s)(?:(?!==> ).)*==> (?:(?!==> ).)*"
"""A text holding `==> ` exactly once."""


def py(script: str) -> str:
    """The command string `<python> -c <script>`, the script shell-quoted (the test's `_py`)."""
    return f"{PYTHON} -c {shlex.quote(script)}"


def RS(commands: object, worktree: object = C, explore: object = NO_ARG, runner: dict | None = None, **named: object) -> dict:
    """`run_suite(commands=..., worktree=...)` with `explore` when given, a runner built from `runner`, and `named`."""
    args: dict = {"commands": commands, "worktree": worktree, **named}
    if explore is not NO_ARG:
        args["explore"] = explore
    return call("run_suite", runner=runner, **args)


def Rx(code: int, out: str, error: str) -> dict:
    """A two-parameter runner under which every command answers `code`, `out` and `error`."""
    return command_runner(answers=(result_answer([], code, out, error),))


def green(command: object, tail: str) -> dict:
    """A green row of `verified`."""
    return {"command": command, "ok": True, "tail": tail}


def red(command: object, code: int, tail: str) -> dict:
    """A red row of `verified`."""
    return {"command": command, "ok": False, "exit_code": code, "tail": tail}


def ran(index: int, *argvs: list[str], cwd: str = C, overlay: object = "absent") -> dict:
    """Call `index`'s runner got exactly these argvs, each in `cwd` with the env `overlay`."""
    return equals(obs("command_calls", str(index)), [{"argv": argv, "cwd": cwd, "env": overlay} for argv in argvs])


def nothing_ran(index: int) -> dict:
    """Call `index`'s runner was never called."""
    return equals(obs("command_calls", str(index)), [])


def passed(index: int, value: bool = True) -> dict:
    """Call `index`'s result says `passed` is `value`."""
    return equals(ret(index, "passed"), value)


def commands_of(index: int, *commands: object) -> list[dict]:
    """Call `index`'s `verified` rows are exactly these commands, in order."""
    return [check(ret(index, "verified"), "length", value=len(commands))] + [
        equals(ret(index, "verified", row, "command"), command) for row, command in enumerate(commands)
    ]


def tool(name: str) -> list[dict]:
    """An executable `name` in `BIN`, put in front of `PATH` (the pin's patched `shutil.which`)."""
    return [write(f"{BIN}/{name}", "#!/bin/sh\n"), chmod(f"{BIN}/{name}", 493)]


def logs(stdout: str, stderr: str) -> list[dict]:
    """`L/stdout.log` and `L/stderr.log` hold exactly these texts."""
    return [equals(obs("files", f"{L}/stdout.log"), stdout), equals(obs("files", f"{L}/stderr.log"), stderr)]


LOG_FILES = {"files": [f"{L}/stdout.log", f"{L}/stderr.log"]}
"""The observation of both logs."""


def marker(name: str) -> str:
    """The path of a marker file in the case folder."""
    return f"{CASE}/{name}"


def write_marker(name: str, then: str = "") -> str:
    """A command that writes `ran` to the marker `name` (then runs `then`)."""
    return py(f"open({marker(name)!r}, 'w').write('ran'){then}")


def probe_case(name: str, inherited: dict, overlay: object, checks: list[dict], observe: dict | None = None) -> dict:
    """`run_command([<python>, -c, PROBE], C[, env=overlay])` under the `inherited` variables and `PROBE_PATH`."""
    args: dict = {"argv": [PYTHON, "-c", PROBE], "cwd": C}
    if overlay is not None:
        args["env"] = overlay
    do = [env(PATH=PROBE_PATH, **inherited), call("run_command", **args)]
    return case("verify", name, do, ["returned"], [equals(ret(0, "exit_code"), 0), *checks], observe)


def seen(name: str, value: str | None) -> dict:
    """The probe's JSON shows the variable `name` as `value`."""
    shown = "null" if value is None else f'"{value}"'
    return contains(ret(0, "stdout"), f'"{name}": {shown}')


def ids_probe(target: str) -> str:
    """A command writing the two ids it sees, as JSON, to `target`."""
    return py(
        "import json, os, pathlib; "
        f"pathlib.Path({target!r}).write_text(json.dumps("
        "{k: os.environ.get(k) for k in ('AM_RUN_ID', 'AM_CARD_ID')}))"
    )


UV_EXPLORE = {"verification": {"fullSuite": ["uv run pytest"], "typecheck": "uv run mypy", "lint": ["uv run ruff check"]}}
"""The explore of `typecheck_and_lint_run_after_the_suite_in_order`."""

NONE_LIKE = [
    "none",
    "None",
    "NONE (CLAUDE.md: there is no separate lint or typecheck command)",
    "none - this repo has no typecheck",
    "n/a",
    "N/A: nothing to run",
    "null",
    "nil",
]
"""The pin's none-like Explore entries, in row order."""

MALFORMED = [
    ("None", None),
    ("nonsense", "nonsense"),
    ("7", 7),
    ("explore3", []),
    ("explore4", {}),
    ("explore5", {"other": {"typecheck": "uv run mypy"}}),
    ("explore6", {"verification": None}),
    ("explore7", {"verification": "uv run mypy"}),
    ("explore8", {"verification": ["uv run mypy"]}),
    ("explore9", {"verification": {}}),
    ("explore10", {"verification": {"typecheck": None, "lint": None}}),
]
"""The pin's malformed or absent explores, by pin id."""

WRONG_TYPE = [
    {"typecheck": "", "lint": [7]},
    {"typecheck": "", "lint": ["uv run ruff check", ["ruff", 7]]},
    {"typecheck": 7, "lint": []},
    {"typecheck": "", "lint": 7},
    {"typecheck": "", "lint": "uv run ruff check"},
    {"typecheck": "uv run 'mypy", "lint": []},
]
"""The pin's wrong-type verifications, in row order."""

OVERLAYS = [
    ({"card": "c-1"}, {"AM_CARD_ID": "c-1"}),
    ({"run_id": "r-1"}, {"AM_RUN_ID": "r-1"}),
    ({"run_id": "", "card": "c-1"}, {"AM_CARD_ID": "c-1"}),
    ({"run_id": "r-1", "card": "   "}, {"AM_RUN_ID": "r-1"}),
]
"""The pin's ids and the overlay each gives, in row order."""

BLANK_IDS = [{"run_id": "", "card": ""}, {"run_id": "   ", "card": "\t"}, {"run_id": None, "card": "  "}]
"""The pin's blank ids, in row order."""

NON_STRING_IDS = [
    ("card_123", "card", 123, "123"),
    ("run_id_value1", "run_id", ["r-1"], "['r-1']"),
    ("card_c_1", "card", encoded("c-1"), "b'c-1'"),
]
"""The pin's non-string ids: pin id, name, value, and the value's repr."""

SIGNALS = [("SIGKILL", -9), ("SIGTERM", -15), ("SIGSEGV", -11)]
"""The pin's signal rows."""

NOISY_E = "\x1b[31m" + "E" * 400 + "\x1b[0m"
"""The ANSI-coloured over-long stderr of `ansi_colour_and_over_long_lines_are_flattened_in_the_result`."""

NOISY_P = "\x1b[32m" + "P" * 5000 + "\x1b[0m"
"""The ANSI-coloured over-long stdout of `the_exit_code_survives_over_long_and_ansi_stream_content`."""

HUGE = py("import sys; sys.stdout.write('y' * 200000)")
"""The command of `a_huge_output_is_logged_in_full`."""

HUGE_LOG = f"==> {HUGE} (exit 0)\n" + "y" * 200000 + "\n"
"""The stdout log `a_huge_output_is_logged_in_full` expects."""

RED_STREAMS = py(
    "import sys; sys.stdout.write('A' * 700 + '\\nline two\\n7 passed\\n'); sys.stderr.write('E first\\nE second\\n'); raise SystemExit(1)"
)
"""The red command of `a_red_commands_full_streams_are_logged_verbatim_under_its_header`."""

TWO_RESULTS = [py("print('ok')"), py("print('bad'); raise SystemExit(1)")]
"""A green then a red command."""

FAILING_TYPECHECK = py("import sys; sys.stderr.write('error: 2 type errors\\n'); sys.exit(1)")
"""The typecheck of `a_failing_typecheck_fails_the_suite_and_stops_lint`."""

FIRST_LINT = py("print('E501 line too long'); raise SystemExit(1)")
"""The failing lint of `a_failing_lint_after_a_green_typecheck_names_the_lint_command`."""

ENGINE_LINT = write_marker("lint-ran.txt", "; print('clean')")
"""The lint of `the_engine_binds_the_real_explore_dump_into_the_run`."""

ENGINE_DUMP = {
    "refused": False,
    "reason": None,
    "summary": "verify runs Explore's typecheck and lint",
    "verification": {"full_suite": [py("raise SystemExit(9)")], "typecheck": py("print('0 errors')"), "lint": [ENGINE_LINT]},
}
"""`ExploreResult(...).model_dump(mode="json")` of `the_engine_binds_the_real_explore_dump_into_the_run`, as a literal."""


def _helpers() -> list[dict]:
    """The cases of the pure helpers, `last_line` to `exit_label`."""
    return [
        case(
            "verify",
            "last_line_is_the_last_non_empty_trimmed_line",
            [call("last_line", text="mise tools: python@3.12\n  42 passed  \n\n")],
            ["returned"],
            [equals(ret(0), "42 passed")],
        ),
        case(
            "verify",
            "last_line_is_empty_for_empty_whitespace_and_none",
            [call("last_line", text=""), call("last_line", text="   \n\t\n"), call("last_line", text=None)],
            ["returned"] * 3,
            [equals(ret(0), ""), equals(ret(1), ""), equals(ret(2), "")],
        ),
        case(
            "verify",
            "last_line_drops_the_carriage_return_of_crlf_output",
            [call("last_line", text="first\r\nsecond\r\n")],
            ["returned"],
            [equals(ret(0), "second")],
        ),
        case(
            "verify",
            "plain_text_strips_ansi_sequences_and_control_characters",
            [call("plain_text", text="\x1b[31mred\x1b[0m\tfail\x07")],
            ["returned"],
            [equals(ret(0), "red fail")],
        ),
        case(
            "verify",
            "plain_text_truncates_past_the_cap_with_one_ellipsis",
            [
                call("plain_text", text="x" * 301, max_chars=300),
                call("plain_text", text="x" * 300, max_chars=300),
                call("plain_text", text="y" * 400),
            ],
            ["returned"] * 3,
            [equals(ret(0), "x" * 300 + "…"), equals(ret(1), "x" * 300), equals(ret(2), "y" * 300 + "…")],
        ),
        case("verify", "plain_text_is_the_empty_string_for_none", [call("plain_text", text=None)], ["returned"], [equals(ret(0), "")]),
        case(
            "verify",
            "command_diagnostic_prefers_the_last_stderr_line",
            [call("command_diagnostic", stdout="out line", stderr="boom: failed\n", fallback="fallback")],
            ["returned"],
            [equals(ret(0), "boom: failed")],
        ),
        case(
            "verify",
            "command_diagnostic_falls_back_to_stdout_when_stderr_is_blank",
            [call("command_diagnostic", stdout="banner\nERROR: 3 lint problems\n", stderr="  \n", fallback="fallback")],
            ["returned"],
            [equals(ret(0), "ERROR: 3 lint problems")],
        ),
        case(
            "verify",
            "command_diagnostic_falls_back_to_the_bare_message_when_both_are_blank",
            [call("command_diagnostic", stdout="", stderr="", fallback="./gate.sh exited with code 2")],
            ["returned"],
            [equals(ret(0), "./gate.sh exited with code 2")],
        ),
        case(
            "verify",
            "command_diagnostic_never_returns_an_empty_string",
            [
                call("command_diagnostic", stdout="", stderr="", fallback="   "),
                call("command_diagnostic", stdout=None, stderr=None, fallback=None),
            ],
            ["returned"] * 2,
            [equals(ret(0), "no output"), equals(ret(1), "no output")],
        ),
        *[
            case(
                "verify",
                f"exit_label_formats_codes_verbatim_{code}",
                [call("exit_label", exit_code=code)],
                ["returned"],
                [equals(ret(0), f"exit {code}")],
            )
            for code in (1, 2, 300)
        ],
        *[
            case(
                "verify",
                f"exit_label_names_the_signal_of_a_negative_code_{name}",
                [call("exit_label", exit_code=code)],
                ["returned"],
                [equals(ret(0), f"exit {code} (signal {name})")],
            )
            for name, code in SIGNALS
        ],
        case(
            "verify",
            "exit_label_falls_back_to_the_bare_number_for_an_unknown_signal",
            [call("exit_label", exit_code=-200)],
            ["returned"],
            [equals(ret(0), "exit -200 (signal 200)")],
        ),
    ]


def _real_runs() -> list[dict]:
    """The cases that run real commands through `run_suite`, from a single green command to a killed one."""
    stderr_red = py("import sys; sys.stderr.write('AssertionError: boom\\n'); sys.exit(1)")
    stdout_red = py("print('ERROR: 3 lint problems'); raise SystemExit(2)")
    stop_red = py("raise SystemExit(1)")
    silent = py("raise SystemExit(3)")
    green_looking = py("print('7 passed'); raise SystemExit(1)")
    killed = py("import os, signal; os.kill(os.getpid(), signal.SIGKILL)")
    single = py("print('banner'); print('7 passed')")
    one, two, three = py("print('one')"), py("print('two')"), py("print('three')")
    return [
        case(
            "verify",
            "a_single_green_command_passes_with_its_last_stdout_line",
            [RS([single])],
            ["returned"],
            [passed(0), equals(ret(0, "detail"), ""), equals(ret(0, "verified"), [green(single, "7 passed")])],
        ),
        case(
            "verify",
            "every_green_command_runs_in_order",
            [RS([one, two, three])],
            ["returned"],
            [
                passed(0),
                *commands_of(0, one, two, three),
                equals(ret(0, "verified", 0, "tail"), "one"),
                equals(ret(0, "verified", 1, "tail"), "two"),
                equals(ret(0, "verified", 2, "tail"), "three"),
            ],
        ),
        case(
            "verify",
            "commands_run_with_cwd_set_to_the_worktree",
            [mkdir(WT), RS([py("import os; print(os.path.realpath(os.getcwd()))")], WT)],
            ["returned"],
            [equals(ret(0, "verified", 0, "tail"), WT)],
        ),
        case(
            "verify",
            "an_empty_command_list_passes_with_nothing_verified",
            [RS([])],
            ["returned"],
            [equals(ret(0), {"passed": True, "verified": [], "detail": ""})],
        ),
        case(
            "verify",
            "run_suite_leaves_the_worktree_and_the_repo_untouched",
            [repo(R), capture("head", R, "rev-parse", "HEAD"), RS([py("print('green')")], R)],
            ["returned"],
            [passed(0), equals(obs("trees", R, "status"), ""), same_as(obs("trees", R, "sha"), obs("captured", "head"))],
            {"trees": [R]},
        ),
        case(
            "verify",
            "a_red_command_reports_its_stderr_line",
            [RS([stderr_red])],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified"), [red(stderr_red, 1, "exit 1 — AssertionError: boom")]),
                equals(ret(0, "detail"), f"verification failed: {stderr_red} — exit 1 — AssertionError: boom"),
            ],
        ),
        case(
            "verify",
            "a_red_command_with_a_stdout_only_diagnostic_reports_that_stdout_line",
            [RS([stdout_red])],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified", 0, "ok"), False),
                equals(ret(0, "verified", 0, "exit_code"), 2),
                equals(ret(0, "verified", 0, "tail"), "exit 2 — ERROR: 3 lint problems"),
                contains(ret(0, "detail"), "ERROR: 3 lint problems"),
            ],
        ),
        case(
            "verify",
            "a_red_command_stops_the_commands_after_it",
            [RS([stop_red, write_marker("second-ran.txt")])],
            ["returned"],
            [passed(0, False), *commands_of(0, stop_red), equals(obs("files", marker("second-ran.txt")), None)],
            {"files": [marker("second-ran.txt")]},
        ),
        case(
            "verify",
            "a_silent_red_command_still_carries_a_tail_and_a_detail",
            [RS([silent])],
            ["returned"],
            [
                equals(ret(0, "verified", 0, "tail"), "exit 3 — no output"),
                equals(ret(0, "detail"), f"verification failed: {silent} — exit 3 — no output"),
            ],
        ),
        case(
            "verify",
            "undecodable_output_is_replaced_rather_than_crashing_the_step",
            [RS([py("import sys; sys.stdout.buffer.write(b'\\xff\\xfe done\\n')")])],
            ["returned"],
            [passed(0), check(ret(0, "verified", 0, "tail"), "ends_with", value="done")],
        ),
        case(
            "verify",
            "a_huge_real_output_is_capped_at_three_hundred_characters",
            [RS([py("print('z' * 5000)")])],
            ["returned"],
            [equals(ret(0, "verified", 0, "tail"), "z" * 300 + "…")],
        ),
        case(
            "verify",
            "ansi_colour_and_over_long_lines_are_flattened_in_the_result",
            [RS(["fake-linter"], runner=Rx(1, "", NOISY_E))],
            ["returned"],
            [
                equals(ret(0, "verified", 0, "tail"), "exit 1 — " + "E" * 291 + "…"),
                equals(ret(0, "detail"), f"verification failed: fake-linter — exit 1 — {'E' * 400}"),
            ],
        ),
        case(
            "verify",
            "a_red_command_with_a_green_looking_last_line_names_its_exit_code",
            [RS([green_looking])],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified"), [red(green_looking, 1, "exit 1 — 7 passed")]),
                equals(ret(0, "detail"), f"verification failed: {green_looking} — exit 1 — 7 passed"),
            ],
        ),
        case(
            "verify",
            "a_command_killed_by_a_signal_is_reported_as_that_signal",
            [RS([killed])],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified", 0, "exit_code"), -9),
                equals(ret(0, "verified", 0, "tail"), "exit -9 (signal SIGKILL) — no output"),
                check(ret(0, "detail"), "ends_with", value="— exit -9 (signal SIGKILL) — no output"),
            ],
        ),
    ]


def _scripted_results() -> list[dict]:
    """The cases whose runner answers a scripted result, and the argv and launch cases after them."""
    red_first = command_runner(answers=(result_answer(["red"], 1, "1 failed\n", ""), FINE))
    unlaunchable = command_runner(answers=(raise_answer([], "FileNotFoundError"),))
    unrunnable = command_runner(answers=(raise_answer([], "PermissionError"),))
    return [
        case(
            "verify",
            "a_signal_style_code_from_the_runner_is_labelled_with_its_name",
            [RS(["fake-suite"], runner=Rx(-11, "", "Segmentation fault\n"))],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified"), [red("fake-suite", -11, "exit -11 (signal SIGSEGV) — Segmentation fault")]),
                equals(ret(0, "detail"), "verification failed: fake-suite — exit -11 (signal SIGSEGV) — Segmentation fault"),
            ],
        ),
        case(
            "verify",
            "an_unknown_negative_code_falls_back_to_the_bare_number",
            [RS(["fake-suite"], runner=Rx(-200, "", ""))],
            ["returned"],
            [equals(ret(0, "verified", 0, "exit_code"), -200), equals(ret(0, "verified", 0, "tail"), "exit -200 (signal 200) — no output")],
        ),
        case(
            "verify",
            "the_exit_code_survives_over_long_and_ansi_stream_content",
            [RS(["fake-suite"], runner=Rx(2, NOISY_P, ""))],
            ["returned"],
            [
                equals(ret(0, "verified", 0, "exit_code"), 2),
                equals(ret(0, "verified", 0, "tail"), "exit 2 — " + "P" * 291 + "…"),
                check(ret(0, "detail"), "starts_with", value="verification failed: fake-suite — exit 2 — "),
                check(ret(0, "detail"), "length", value=601),
                check(ret(0, "detail"), "lacks", value="\x1b"),
            ],
        ),
        case(
            "verify",
            "a_green_stdout_under_an_unrelated_stderr_line_still_leads_with_the_code",
            [RS(["fake-suite"], runner=Rx(1, "7 passed\n", "DeprecationWarning: old API\n"))],
            ["returned"],
            [
                equals(ret(0, "verified", 0, "tail"), "exit 1 — DeprecationWarning: old API"),
                equals(ret(0, "detail"), "verification failed: fake-suite — exit 1 — DeprecationWarning: old API"),
            ],
        ),
        case(
            "verify",
            "a_crlf_diagnostic_leaves_no_carriage_return_in_the_tail",
            [RS(["fake-suite"], runner=Rx(1, "", "boom  \r\n\r\n"))],
            ["returned"],
            [
                equals(ret(0, "verified", 0, "tail"), "exit 1 — boom"),
                equals(ret(0, "detail"), "verification failed: fake-suite — exit 1 — boom"),
            ],
        ),
        case(
            "verify",
            "an_out_of_range_positive_code_is_reported_verbatim",
            [RS(["fake-suite"], runner=Rx(300, "", "weird\n"))],
            ["returned"],
            [equals(ret(0, "verified", 0, "exit_code"), 300), equals(ret(0, "verified", 0, "tail"), "exit 300 — weird")],
        ),
        case(
            "verify",
            "a_red_argv_command_keeps_its_sequence_and_shows_its_joined_argv",
            [RS([tuple_of("fake", "suite")], runner=Rx(1, "", ""))],
            ["returned"],
            [
                equals(ret(0, "verified"), [red({"$tuple": ["fake", "suite"]}, 1, "exit 1 — no output")]),
                equals(ret(0, "detail"), "verification failed: fake suite — exit 1 — no output"),
            ],
        ),
        case(
            "verify",
            "only_the_red_row_after_green_rows_gains_an_exit_code",
            [RS(["one", "two", "red"], runner=red_first)],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified"), [green("one", "fine"), green("two", "fine"), red("red", 1, "exit 1 — 1 failed")]),
                check(ret(0), "keys", value=["detail", "passed", "verified"]),
            ],
        ),
        case(
            "verify",
            "a_command_that_cannot_be_launched_raises_verify_error",
            [RS(["definitely-not-a-real-binary --version"], runner=unlaunchable)],
            ["raised:VerifyError"],
            [contains(err(0, "message"), "definitely-not-a-real-binary")],
        ),
        case(
            "verify",
            "an_unrunnable_command_raises_verify_error_too",
            [RS(["./not-executable.sh"], runner=unrunnable)],
            ["raised:VerifyError"],
            [contains(err(0, "message"), "./not-executable.sh")],
        ),
        case(
            "verify",
            "blank_and_empty_command_entries_are_skipped",
            [RS(["", "   ", "echo hi", []], runner=R0)],
            ["returned"],
            [ran(0, ["echo", "hi"]), passed(0), *commands_of(0, "echo hi")],
        ),
        case(
            "verify",
            "a_command_of_the_wrong_type_raises_before_anything_runs",
            [RS(["echo hi", 7], runner=R0), RS([["echo", 7]], runner=R0)],
            ["raised:ValueError"] * 2,
            [nothing_ran(0), nothing_ran(1)],
        ),
        case("verify", "commands_that_are_not_iterable_raise_value_error", [RS(7)], ["raised:ValueError"], []),
        case(
            "verify",
            "a_missing_relative_or_non_directory_worktree_raises",
            [
                RS(["echo hi"], "relative/path", runner=R0),
                RS(["echo hi"], f"{C}/missing", runner=R0),
                write(f"{C}/file.txt", "not a directory"),
                RS(["echo hi"], f"{C}/file.txt", runner=R0),
            ],
            ["raised:ValueError"] * 3,
            [nothing_ran(0), nothing_ran(1), nothing_ran(2)],
        ),
        case(
            "verify",
            "a_command_string_is_split_into_argv_and_never_handed_to_a_shell",
            [RS(["uv run pytest -k 'not slow' > /var/out"], runner=R0)],
            ["returned"],
            [ran(0, ["uv", "run", "pytest", "-k", "not slow", ">", "/var/out"])],
        ),
        case(
            "verify",
            "shell_metacharacters_are_not_interpreted_by_a_real_process",
            [RS([f"{py('print(1)')} ; touch {marker('shell-ran.txt')}"])],
            ["returned"],
            [passed(0), equals(obs("files", marker("shell-ran.txt")), None)],
            {"files": [marker("shell-ran.txt")]},
        ),
        case(
            "verify",
            "argv_sequences_and_a_path_worktree_are_accepted",
            [RS(tuple_of(tuple_of("echo", "hi")), path(C), runner=R0)],
            ["returned"],
            [ran(0, ["echo", "hi"]), equals(ret(0, "verified", 0, "command"), {"$tuple": ["echo", "hi"]}), passed(0)],
        ),
    ]


def _explore() -> list[dict]:
    """The cases of Explore's typecheck and lint."""
    pytest_argv, mypy_argv, ruff_argv = ["uv", "run", "pytest"], ["uv", "run", "mypy"], ["uv", "run", "ruff", "check"]
    none_like = [
        case(
            "verify",
            f"a_none_like_typecheck_or_lint_entry_is_skipped_not_run_none_like{row}",
            [RS(["uv run pytest"], C, {"verification": {"typecheck": text, "lint": [text, "uv run ruff check"]}}, R0)],
            ["returned"],
            [ran(0, pytest_argv, ruff_argv), passed(0), *commands_of(0, "uv run pytest", "uv run ruff check")],
        )
        for row, text in enumerate(NONE_LIKE)
    ]
    malformed = [
        case(
            "verify",
            f"a_malformed_or_absent_verification_runs_only_the_suite_{name}",
            [RS(["uv run pytest"], C, explore, R0)],
            ["returned"],
            [ran(0, pytest_argv), passed(0)],
        )
        for name, explore in MALFORMED
    ]
    wrong_type = [
        case(
            "verify",
            f"a_wrong_type_explore_entry_raises_before_anything_runs_verification{row}",
            [RS(["uv run pytest"], C, {"verification": verification}, R0)],
            ["raised:ValueError"],
            [nothing_ran(0)],
        )
        for row, verification in enumerate(WRONG_TYPE)
    ]
    snake = {
        "verification": {
            "full_suite": ["uv run pytest", "uv run pytest tests/e2e"],
            "typecheck": "uv run mypy",
            "lint": ["uv run ruff check"],
        }
    }
    two_lints = {"verification": {"typecheck": "uv run mypy", "lint": ["uv run ruff check", "uv run ruff format --check"]}}
    empty = {"verification": {"typecheck": "", "lint": []}}
    blank = {"verification": {"typecheck": "   ", "lint": ["", "  ", "uv run ruff check"]}}
    return [
        case(
            "verify",
            "typecheck_and_lint_run_after_the_suite_in_order",
            [RS(["uv run pytest"], C, UV_EXPLORE, R0)],
            ["returned"],
            [
                ran(0, pytest_argv, mypy_argv, ruff_argv),
                passed(0),
                equals(ret(0, "detail"), ""),
                equals(
                    ret(0, "verified"), [green("uv run pytest", "fine"), green("uv run mypy", "fine"), green("uv run ruff check", "fine")]
                ),
            ],
        ),
        case(
            "verify",
            "every_lint_command_runs_in_list_order",
            [RS(["uv run pytest"], C, two_lints, R0)],
            ["returned"],
            [ran(0, pytest_argv, mypy_argv, ruff_argv, ["uv", "run", "ruff", "format", "--check"])],
        ),
        case(
            "verify",
            "the_snake_case_dump_the_engine_binds_is_read_and_full_suite_is_ignored",
            [RS(["uv run pytest"], C, snake, R0)],
            ["returned"],
            [ran(0, pytest_argv, mypy_argv, ruff_argv)],
        ),
        case(
            "verify", "no_explore_means_only_the_suite", [RS(["uv run pytest"], runner=R0)], ["returned"], [ran(0, pytest_argv), passed(0)]
        ),
        case(
            "verify",
            "an_empty_typecheck_and_empty_lint_run_only_the_suite",
            [RS(["x"], C, empty, R0), RS([], C, empty, R0)],
            ["returned"] * 2,
            [ran(0, ["x"]), passed(0), equals(ret(1), {"passed": True, "verified": [], "detail": ""})],
        ),
        case(
            "verify",
            "a_blank_typecheck_and_blank_lint_entries_are_skipped",
            [RS(["uv run pytest"], C, blank, R0)],
            ["returned"],
            [ran(0, pytest_argv, ruff_argv), *commands_of(0, "uv run pytest", "uv run ruff check")],
        ),
        *none_like,
        case(
            "verify",
            "a_real_command_that_merely_starts_with_none_letters_still_runs",
            [
                *tool("nonexistent-checker"),
                path_prepend(BIN),
                RS([], C, {"verification": {"typecheck": "nonexistent-checker --strict", "lint": []}}, R0),
            ],
            ["returned"],
            [ran(0, ["nonexistent-checker", "--strict"])],
        ),
        case(
            "verify", "a_none_like_verify_command_from_the_cli_is_still_run", [RS(["none"], C, None, R0)], ["returned"], [ran(0, ["none"])]
        ),
        *malformed,
        *wrong_type,
    ]


def _explore_runs() -> list[dict]:
    """The cases of Explore's commands run for real, the unlaunchable typecheck and the engine's binding."""
    suite, ok = py("print('5 passed')"), py("print('ok')")
    silent_typecheck = py("raise SystemExit(3)")
    zero_errors = py("print('0 errors')")
    stop_red = py("raise SystemExit(1)")
    mypy_missing = command_runner(record=True, answers=(raise_answer(["definitely-not-mypy"], "FileNotFoundError"), FINE))
    files = {"files": [marker("lint-ran.txt"), marker("second-lint-ran.txt"), marker("typecheck-ran.txt")]}
    return [
        case(
            "verify",
            "a_failing_typecheck_fails_the_suite_and_stops_lint",
            [RS([suite], C, {"verification": {"typecheck": FAILING_TYPECHECK, "lint": [write_marker("lint-ran.txt")]}})],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified"), [green(suite, "5 passed"), red(FAILING_TYPECHECK, 1, "exit 1 — error: 2 type errors")]),
                equals(ret(0, "detail"), f"verification failed: {FAILING_TYPECHECK} — exit 1 — error: 2 type errors"),
                equals(obs("files", marker("lint-ran.txt")), None),
            ],
            files,
        ),
        case(
            "verify",
            "a_silent_failing_typecheck_still_carries_a_tail_and_a_detail",
            [RS([ok], C, {"verification": {"typecheck": silent_typecheck, "lint": []}})],
            ["returned"],
            [
                passed(0, False),
                equals(ret(0, "verified", -1), red(silent_typecheck, 3, "exit 3 — no output")),
                check(ret(0, "detail"), "starts_with", value="verification failed:"),
                contains(ret(0, "detail"), "— exit 3 — no output"),
            ],
        ),
        case(
            "verify",
            "a_failing_lint_after_a_green_typecheck_names_the_lint_command",
            [RS([ok], C, {"verification": {"typecheck": zero_errors, "lint": [FIRST_LINT, write_marker("second-lint-ran.txt")]}})],
            ["returned"],
            [
                passed(0, False),
                check(ret(0, "verified"), "length", value=3),
                equals(ret(0, "verified", 0, "ok"), True),
                equals(ret(0, "verified", 1, "ok"), True),
                equals(ret(0, "verified", 2, "ok"), False),
                equals(ret(0, "verified", -1, "command"), FIRST_LINT),
                equals(ret(0, "verified", -1, "tail"), "exit 1 — E501 line too long"),
                equals(ret(0, "detail"), f"verification failed: {FIRST_LINT} — exit 1 — E501 line too long"),
                equals(obs("files", marker("second-lint-ran.txt")), None),
            ],
            files,
        ),
        case(
            "verify",
            "a_red_suite_command_stops_before_typecheck_runs",
            [RS([stop_red], C, {"verification": {"typecheck": write_marker("typecheck-ran.txt"), "lint": []}})],
            ["returned"],
            [passed(0, False), *commands_of(0, stop_red), equals(obs("files", marker("typecheck-ran.txt")), None)],
            files,
        ),
        case(
            "verify",
            "an_unlaunchable_typecheck_raises_verify_error",
            [
                *tool("definitely-not-mypy"),
                path_prepend(BIN),
                RS(["uv run pytest"], C, {"verification": {"typecheck": "definitely-not-mypy .", "lint": []}}, mypy_missing),
            ],
            ["raised:VerifyError"],
            [contains(err(0, "message"), "definitely-not-mypy"), ran(0, ["uv", "run", "pytest"], ["definitely-not-mypy", "."])],
        ),
        case(
            "verify",
            "the_engine_binds_the_real_explore_dump_into_the_run",
            [RS([suite], C, ENGINE_DUMP)],
            ["returned"],
            [passed(0), *commands_of(0, suite, zero_errors, ENGINE_LINT), equals(obs("files", marker("lint-ran.txt")), "ran")],
            {"files": [marker("lint-ran.txt")]},
        ),
        case(
            "verify",
            "the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase",
            [RS([suite])],
            ["returned"],
            [equals(ret(0), {"passed": True, "verified": [green(suite, "5 passed")], "detail": ""})],
        ),
    ]


def _logged() -> list[dict]:
    """The cases of the persisted output under `log_dir`."""
    first, second = py("import sys; print('one'); sys.stderr.write('warn one\\n')"), py("print('two')")
    red_two, never = py("print('red'); raise SystemExit(2)"), py("print('never')")
    suite, typecheck, lint = py("print('suite')"), py("print('types')"), py("print('lint')")
    undecodable = py("import sys; sys.stdout.buffer.write(b'ok \\xff done\\n')")
    no_newline = command_runner(answers=(result_answer(["first"], 0, "no newline", ""), result_answer(["second"], -9, "", "killed")))
    missing = command_runner(answers=(raise_answer(["missing-cmd"], "FileNotFoundError"), result_answer([], 0, "fine\n", "warn\n")))
    always_missing = command_runner(answers=(raise_answer([], "FileNotFoundError"),))
    huge = hashlib.sha256(HUGE_LOG.encode()).hexdigest()
    return [
        case(
            "verify",
            "a_red_commands_full_streams_are_logged_verbatim_under_its_header",
            [mkdir(WT), mkdir(L), RS([RED_STREAMS], WT, log_dir=path(L))],
            ["returned"],
            [
                passed(0, False),
                *logs(
                    f"==> {RED_STREAMS} (exit 1)\n" + "A" * 700 + "\nline two\n7 passed\n",
                    f"==> {RED_STREAMS} (exit 1)\nE first\nE second\n",
                ),
            ],
            LOG_FILES,
        ),
        case(
            "verify",
            "a_clean_suite_keeps_both_logs_with_one_section_per_command_in_order",
            [
                mkdir(WT),
                mkdir(L),
                write(f"{L}/stdout.log", "stale\n"),
                write(f"{L}/stderr.log", "stale\n"),
                RS([first, second], WT, log_dir=path(L)),
            ],
            ["returned"],
            [
                passed(0),
                *logs(
                    f"==> {first} (exit 0)\none\n==> {second} (exit 0)\ntwo\n", f"==> {first} (exit 0)\nwarn one\n==> {second} (exit 0)\n"
                ),
            ],
            LOG_FILES,
        ),
        case(
            "verify",
            "a_command_after_a_red_one_never_runs_and_gets_no_section",
            [mkdir(WT), mkdir(L), RS([red_two, never], WT, log_dir=path(L))],
            ["returned"],
            [
                *logs(f"==> {red_two} (exit 2)\nred\n", f"==> {red_two} (exit 2)\n"),
                check(obs("files", f"{L}/stdout.log"), "matches", value=ONE_HEADER),
                check(obs("files", f"{L}/stderr.log"), "matches", value=ONE_HEADER),
            ],
            LOG_FILES,
        ),
        case(
            "verify",
            "no_log_dir_writes_nothing_and_returns_the_same_result",
            [
                mkdir(WT),
                mkdir(L),
                mkdir(f"{C}/data"),
                env(XDG_DATA_HOME=f"{C}/data"),
                snapshot("before", "<data>"),
                RS(TWO_RESULTS, WT),
                snapshot("after", "<data>"),
                RS(TWO_RESULTS, WT, log_dir=path(L)),
            ],
            ["returned"] * 2,
            [
                equals(obs("dirs", WT), []),
                same_as(obs("snapshots", "after"), obs("snapshots", "before")),
                same_as(ret(1), ret(0)),
                check(ret(1), "keys", value=["detail", "passed", "verified"]),
            ],
            {"dirs": [WT]},
        ),
        case(
            "verify",
            "a_stream_without_a_trailing_newline_still_ends_its_section_on_a_line_of_its_own",
            [mkdir(L), RS(["first", "second"], runner=no_newline, log_dir=path(L))],
            ["returned"],
            logs(
                "==> first (exit 0)\nno newline\n==> second (exit -9 (signal SIGKILL))\n",
                "==> first (exit 0)\n==> second (exit -9 (signal SIGKILL))\nkilled\n",
            ),
            LOG_FILES,
        ),
        case(
            "verify",
            "an_unlaunchable_command_keeps_the_sections_of_the_commands_before_it",
            [mkdir(L), RS(["ok-cmd", "missing-cmd"], runner=missing, log_dir=path(L))],
            ["raised:VerifyError"],
            [contains(err(0, "message"), "missing-cmd"), *logs("==> ok-cmd (exit 0)\nfine\n", "==> ok-cmd (exit 0)\nwarn\n")],
            LOG_FILES,
        ),
        case(
            "verify",
            "an_unlaunchable_first_command_leaves_both_logs_present_and_empty",
            [mkdir(L), RS(["missing-cmd"], runner=always_missing, log_dir=path(L))],
            ["raised:VerifyError"],
            logs("", ""),
            LOG_FILES,
        ),
        case(
            "verify",
            "explore_typecheck_and_lint_get_sections_after_the_suite",
            [mkdir(WT), mkdir(L), RS([suite], WT, {"verification": {"typecheck": typecheck, "lint": [lint]}}, log_dir=path(L))],
            ["returned"],
            logs(
                f"==> {suite} (exit 0)\nsuite\n==> {typecheck} (exit 0)\ntypes\n==> {lint} (exit 0)\nlint\n",
                f"==> {suite} (exit 0)\n==> {typecheck} (exit 0)\n==> {lint} (exit 0)\n",
            ),
            LOG_FILES,
        ),
        case(
            "verify",
            "a_huge_output_is_logged_in_full",
            [mkdir(WT), mkdir(L), RS([HUGE], WT, log_dir=path(L))],
            ["returned"],
            [passed(0), equals(obs("digests", f"{L}/stdout.log"), {"length": len(HUGE_LOG), "sha256": huge})],
            {"digests": [f"{L}/stdout.log"]},
        ),
        case(
            "verify",
            "undecodable_output_is_logged_with_replacement_characters",
            [mkdir(WT), mkdir(L), RS([undecodable], WT, log_dir=path(L))],
            ["returned"],
            [equals(obs("files", f"{L}/stdout.log"), f"==> {undecodable} (exit 0)\nok � done\n")],
            LOG_FILES,
        ),
        case(
            "verify",
            "an_unwritable_log_dir_raises_before_any_command_runs",
            [RS(["uv run pytest"], runner=R0, log_dir=path(f"{C}/absent"))],
            ["raised:FileNotFoundError"],
            [nothing_ran(0), contains(err(0, "message"), f"{C}/absent/stdout.log")],
        ),
    ]


def _ids() -> list[dict]:
    """The cases of `AM_RUN_ID` and `AM_CARD_ID` in a command's environment."""
    both = {"AM_RUN_ID": "r-1", "AM_CARD_ID": "c-1"}
    stale = {"AM_RUN_ID": "stale", "AM_CARD_ID": "stale"}
    overlay_7 = {"AM_RUN_ID": "run-7", "AM_CARD_ID": "e2efd21d"}
    explore = {"verification": {"typecheck": "mypy .", "lint": ["ruff check ."]}}
    with_ids, without_ids = marker("with-ids.json"), marker("without-ids.json")
    overlays = [
        case(
            "verify",
            f"the_overlay_holds_only_the_present_ids_ids{row}_overlay{row}",
            [RS(["a"], runner=RE, **ids)],
            ["returned"],
            [ran(0, ["a"], overlay=overlay)],
        )
        for row, (ids, overlay) in enumerate(OVERLAYS)
    ]
    blanks = [
        case("verify", f"blank_ids_count_as_absent_ids{row}", [RS(["a"], runner=R0, **ids)], ["returned"], [passed(0), ran(0, ["a"])])
        for row, ids in enumerate(BLANK_IDS)
    ]
    non_strings = [
        case(
            "verify",
            f"a_non_string_id_raises_before_anything_runs_{name}",
            [RS(["a"], runner=RE, **{key: value})],
            ["raised:ValueError"],
            [nothing_ran(0), contains(err(0, "message"), key), contains(err(0, "message"), shown)],
        )
        for name, key, value, shown in NON_STRING_IDS
    ]
    return [
        probe_case(
            "run_command_overlays_both_ids_on_the_inherited_environment",
            {"AM_TEST_SENTINEL": "kept", "AM_RUN_ID": None, "AM_CARD_ID": None},
            both,
            [
                seen("AM_RUN_ID", "r-1"),
                seen("AM_CARD_ID", "c-1"),
                seen("AM_TEST_SENTINEL", "kept"),
                seen("PATH", PROBE_PATH),
                equals(obs("environ", "PATH"), PROBE_PATH),
            ],
            {"environ": ["PATH"]},
        ),
        probe_case(
            "run_command_overlay_replaces_a_stale_inherited_id",
            {**stale, "AM_TEST_SENTINEL": "kept"},
            both,
            [seen("AM_RUN_ID", "r-1"), seen("AM_CARD_ID", "c-1"), seen("AM_TEST_SENTINEL", "kept")],
        ),
        probe_case(
            "run_command_without_env_never_leaks_an_inherited_id",
            {**stale, "AM_TEST_SENTINEL": "kept"},
            None,
            [
                seen("AM_RUN_ID", None),
                seen("AM_CARD_ID", None),
                seen("AM_TEST_SENTINEL", "kept"),
                seen("PATH", PROBE_PATH),
                equals(obs("environ", "PATH"), PROBE_PATH),
            ],
            {"environ": ["PATH"]},
        ),
        probe_case(
            "run_command_overlay_with_one_id_still_drops_the_other_inherited_one",
            stale,
            {"AM_CARD_ID": "c-1"},
            [seen("AM_RUN_ID", None), seen("AM_CARD_ID", "c-1")],
        ),
        probe_case(
            "run_command_does_not_change_the_parents_environment",
            {"AM_RUN_ID": "outer", "AM_CARD_ID": None},
            both,
            [equals(obs("environ", "AM_RUN_ID"), "outer"), equals(obs("environ", "AM_CARD_ID"), None)],
            {"environ": ["AM_RUN_ID", "AM_CARD_ID"]},
        ),
        case(
            "verify",
            "both_ids_reach_every_planned_command_including_explore_extras",
            [*tool("mypy"), *tool("ruff"), path_prepend(BIN), RS(["uv run pytest"], C, explore, RE, run_id="run-7", card="e2efd21d")],
            ["returned"],
            [passed(0), ran(0, ["uv", "run", "pytest"], ["mypy", "."], ["ruff", "check", "."], overlay=overlay_7)],
        ),
        case(
            "verify",
            "no_ids_call_a_strict_two_parameter_runner_exactly_as_before",
            [RS(["a b", "c"], runner=R0)],
            ["returned"],
            [passed(0), ran(0, ["a", "b"], ["c"])],
        ),
        *overlays,
        *blanks,
        *non_strings,
        case(
            "verify",
            "a_non_string_id_raises_before_the_logs_are_started",
            [mkdir(L), RS(["a"], runner=RE, log_dir=path(L), run_id=7)],
            ["raised:ValueError"],
            [nothing_ran(0), equals(obs("dirs", L), [])],
            {"dirs": [L]},
        ),
        case(
            "verify",
            "ids_do_not_change_the_result_or_the_logs",
            [
                mkdir(WT),
                mkdir(f"{C}/plain"),
                mkdir(f"{C}/ids"),
                RS(TWO_RESULTS, WT, log_dir=path(f"{C}/plain")),
                RS(TWO_RESULTS, WT, log_dir=path(f"{C}/ids"), run_id="r-1", card="c-1"),
            ],
            ["returned"] * 2,
            [
                same_as(ret(1), ret(0)),
                same_as(obs("files", f"{C}/ids/stdout.log"), obs("files", f"{C}/plain/stdout.log")),
                same_as(obs("files", f"{C}/ids/stderr.log"), obs("files", f"{C}/plain/stderr.log")),
            ],
            {"files": [f"{C}/{folder}/{log}" for folder in ("plain", "ids") for log in ("stdout.log", "stderr.log")]},
        ),
        case(
            "verify",
            "the_default_runner_exports_both_ids_to_a_real_command",
            [env(**stale), mkdir(WT), RS([ids_probe(with_ids)], WT, run_id="run-7", card="e2efd21d"), RS([ids_probe(without_ids)], WT)],
            ["returned"] * 2,
            [
                passed(0),
                passed(1),
                equals(obs("files", with_ids), '{"AM_RUN_ID": "run-7", "AM_CARD_ID": "e2efd21d"}'),
                equals(obs("files", without_ids), '{"AM_RUN_ID": null, "AM_CARD_ID": null}'),
            ],
            {"files": [with_ids, without_ids]},
        ),
    ]


VERIFY_CASES: list[dict] = [*_helpers(), *_real_runs(), *_scripted_results(), *_explore(), *_explore_runs(), *_logged(), *_ids()]
"""Every verify case, in the order of the pin's tests."""
```

- [ ] **Step 2: Run the recording test to see it fail**

Run: `uv run pytest tests/scenario/test_seam_recordings.py tests/scenario/test_seam_recorder.py -q`
Expected: `test_the_steps_recording_passes_its_checks` fails with
`verify.last_line_is_the_last_non_empty_trimmed_line: not answered` (the committed recording does not hold the new cases yet); `test_steps_cases_are_well_formed`
passes.

- [ ] **Step 3: Record the steps seam against the pin**

Run: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 2400 uv run python -m tests.scenario.seam_recorder steps`
Expected: `recorded steps -> .../recordings/seams/steps.json`, exit 0; the pin still clean at `74cc2a0`
(`git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing). A failing case is printed as
`steps: <id>: ...`; debug it with the snippet in "How to work through the tasks" (`GROUP = "verify"`).

- [ ] **Step 4: Run the tests to see them pass**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no skips; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add tests/scenario/steps_cases_verify.py tests/scenario/recordings/seams/steps.json
git commit -m "test: the verify step recorded as a seam

recorded: seam steps (176 cases, of which 119 verify, masked, two identical passes), against am 74cc2a0"
```

### Task 7: The plan_check group recorded

**Files:**
- Modify: `tests/scenario/steps_cases_plan_check.py` (41 cases)
- Recorded: `tests/scenario/recordings/seams/steps.json`

**Interfaces:**
- Consumes: the builders of `steps_builders` (Task 3), the driver (Task 4).
- Produces: `PLAN_CHECK_CASES`, the plan_check cases (finding, gating and marking a plan), carrying the pin's `tests/steps/test_plan_check.py` in pin line order, first
  `plan_check.a_plan_matches_when_the_short_id_is_its_final_segment`. `STEPS_CASES` now holds 217 cases.

- [ ] **Step 1: Write the plan_check cases** — replace `tests/scenario/steps_cases_plan_check.py` with:

```python
"""The plan_check group of the steps seam: one case per pin test of `tests/steps/test_plan_check.py`, in pin line order."""

import re

from tests.scenario.steps_builders import (
    CASE,
    call,
    capture,
    case,
    check,
    contains,
    equals,
    err,
    joined,
    lacks,
    mkdir,
    obs,
    path,
    read_runner,
    ret,
    returned_value,
    same_as,
    write,
    write_bytes,
)

G = "plan_check"
"""The group these cases belong to."""

P = f"{CASE}/.claude/plans"
"""The test's plans directory, `<tmp>/.claude/plans`."""

A = "a32af745"
"""The test's card short id."""

MARKER = "<!-- task-pipeline: validated -->"
"""The pin's `VALIDATED_MARKER`."""

UUID = joined(A, "-0322-4a49-9dd9-44630af9632d")
"""The test's `CARD_UUID`, built at call time."""

PLAN = f"{CASE}/task-rows-a32af745.md"
"""The test's `_plan_file` default path."""

NOT_FOUND = {"found": False, "path": "", "validated": False}
"""The answer for no plan."""

PROSE = f"# plan\n\nValidate appends `{MARKER}` here.\n\nstep one\n"
"""The test's plan whose prose quotes the marker."""

REFUSE = read_runner("a32af745.md", 13, "EACCES: permission denied")
"""The test's `refuse` reader for the plan of `A`."""


def F(card: object, plans_dir: object = path(P), read: dict | None = None, **args: object) -> dict:
    """`find_validated_plan(card=card, plans_dir=plans_dir, ...)`; `plans_dir=None` leaves it out."""
    if plans_dir is not None:
        args["plans_dir"] = plans_dir
    return call("find_validated_plan", runner=read, card=card, **args)


def M(plan_path: object, worktree: object = None, with_worktree: bool = False) -> dict:
    """`mark_validated(plan_path=plan_path[, worktree=worktree])`."""
    if with_worktree:
        return call("mark_validated", plan_path=plan_path, worktree=worktree)
    return call("mark_validated", plan_path=plan_path)


def MC(filename: object, expected: bool) -> tuple[dict, bool]:
    """`matches_card(filename, A)` and the boolean the test expects."""
    return call("matches_card", filename=filename, card=A), expected


def plans(files: dict[str, str]) -> list[dict]:
    """The test's `_plans`: each file written under P."""
    return [write(f"{P}/{name}", text) for name, text in files.items()]


def once(text: str) -> str:
    """A regex matching in full any text holding `text` exactly once."""
    quoted = re.escape(text)
    return f"(?s)(?:(?!{quoted}).)*{quoted}(?:(?!{quoted}).)*"


def last_line(text: str) -> str:
    """A regex matching in full any text whose `splitlines()[-1]` is `text`."""
    return f"(?s)(?:.*\\n)?{re.escape(text)}\\n?"


def booleans(name: str, rows: list[tuple[dict, bool]]) -> dict:
    """A case of calls each returning the boolean beside it."""
    return case(G, name, [row[0] for row in rows], ["returned"] * len(rows), [equals(ret(k), row[1]) for k, row in enumerate(rows)])


def found_dict(name: str) -> dict:
    """The answer for a found, validated plan `name` under P."""
    return {"found": True, "path": f"{P}/{name}", "validated": True}


BAD_IDS = ["A32AF745", "42", "zzzzzzzz", "", "not-a-uuid", None, 42, "a32af745\n", {"title": "no id here"}]
"""The test's malformed cards, the mapping with no id last."""

PLAN_CHECK_CASES: list[dict] = [
    booleans("a_plan_matches_when_the_short_id_is_its_final_segment",
             [MC("task-write-rows-a32af745.md", True), MC("task-a32af745.md", True)]),
    booleans("one_cards_plan_never_answers_for_another",
             [MC("task-deadbeefa32af745.md", False), MC("task-rows-a32af746.md", False), MC("task-rows-a32af745-old.md", False)]),
    booleans("only_md_files_match",
             [MC("task-rows-a32af745.txt", False), MC("task-rows-a32af745", False), MC("task-rows-a32af745tmp", False)]),
    booleans("a_missing_or_non_string_filename_matches_nothing", [MC(None, False), MC("", False)]),
    case(G, "the_newest_matching_plan_wins",
         [call("pick_plan", card=A,
               filenames=["2026-01-task-rows-a32af745.md", "2026-08-task-rows-a32af745.md", "task-other-deadbeef.md"])],
         ["returned"], [equals(ret(0), "2026-08-task-rows-a32af745.md")]),
    case(G, "pick_plan_is_none_when_nothing_matches",
         [call("pick_plan", filenames=["task-other-deadbeef.md"], card=A), call("pick_plan", filenames=[], card=A),
          call("pick_plan", filenames=None, card=A)],
         ["returned"] * 3, [equals(ret(0), None), equals(ret(1), None), equals(ret(2), None)]),
    case(G, "a_full_uuid_resolves_through_dag_short_id",
         [*plans({"task-rows-a32af745.md": "# plan\n"}), F(UUID), F(joined(A, "03224a499dd944630af9632d")),
          F(joined(A.upper(), "-0322-4A49-9DD9-44630AF9632D"))],
         ["returned"] * 3,
         [equals(ret(k), {"found": True, "path": f"{P}/task-rows-a32af745.md", "validated": False}) for k in range(3)]),
    case(G, "an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing",
         [F(bad) for bad in BAD_IDS], ["raised:ValueError"] * len(BAD_IDS), []),
    case(G, "neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run", [F(A, plans_dir=None)], ["raised:ValueError"],
         [contains(err(0, "message"), "plans_dir")]),
    case(G, "a_missing_plans_directory_is_a_normal_answer_not_a_failure", [F(A, plans_dir=None, repo_dir=CASE)], ["returned"],
         [equals(ret(0), NOT_FOUND)]),
    case(G, "a_listable_directory_with_no_matching_plan_finds_nothing",
         [*plans({"task-rows-deadbeef.md": "# plan"}), F(A)], ["returned"], [equals(ret(0), NOT_FOUND)]),
    case(G, "validated_only_when_the_marker_is_literally_present",
         [*plans({"task-rows-a32af745.md": f"# plan\n{MARKER}\nsteps", "task-rows-deadbeef.md": "# plan\nno marker"}), F(A), F("deadbeef")],
         ["returned"] * 2,
         [equals(ret(0), found_dict("task-rows-a32af745.md")),
          equals(ret(1), {"found": True, "path": f"{P}/task-rows-deadbeef.md", "validated": False})]),
    case(G, "a_plan_that_merely_discusses_the_marker_still_counts",
         [*plans({"task-rows-a32af745.md": f"explains that {MARKER} means signed off"}), F(A)], ["returned"],
         [equals(ret(0, "validated"), True)]),
    case(G, "a_near_miss_marker_is_not_validated",
         [*plans({"task-rows-a32af745.md": (
             "<!-- task-pipeline: Validated -->\n<!--task-pipeline: validated-->\n<!-- task_pipeline: validated -->\n")}),
          F(A)],
         ["returned"], [equals(ret(0, "validated"), False)]),
    case(G, "the_newest_plan_on_disk_decides",
         [*plans({"2026-01-task-rows-a32af745.md": f"# old\n{MARKER}",
                  "2026-08-task-rows-a32af745.md": "# re-planned, not yet signed off"}), F(A)],
         ["returned"], [equals(ret(0, "path"), f"{P}/2026-08-task-rows-a32af745.md"), equals(ret(0, "validated"), False)]),
    case(G, "the_card_may_arrive_as_a_uuid_or_a_mapping",
         [*plans({"task-rows-a32af745.md": f"# plan\n{MARKER}"}), F(UUID), F({"id": UUID})], ["returned"] * 2,
         [equals(ret(0, "validated"), True), equals(ret(1, "validated"), True)]),
    case(G, "the_repo_dir_default_finds_the_plans_under_dot_claude",
         [*plans({"task-rows-a32af745.md": f"{MARKER}\n"}), F(A, plans_dir=None, repo_dir=path(CASE))], ["returned"],
         [equals(ret(0, "path"), f"{P}/task-rows-a32af745.md"), equals(ret(0, "validated"), True)]),
    case(G, "an_unreadable_plan_is_found_but_not_validated_and_says_why",
         [*plans({"task-rows-a32af745.md": "# plan"}), F(A, read=REFUSE)], ["returned"],
         [equals(ret(0, "found"), True), equals(ret(0, "validated"), False), equals(ret(0, "path"), f"{P}/task-rows-a32af745.md"),
          contains(ret(0, "error"), "EACCES"), contains(ret(0, "error"), f"{P}/task-rows-a32af745.md")]),
    case(G, "a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash",
         [mkdir(P), write_bytes(f"{P}/task-rows-a32af745.md", b"\xff\xfe\x00plan".hex()), F(A)], ["returned"],
         [equals(ret(0, "found"), True), equals(ret(0, "validated"), False), contains(ret(0, "error"), "could not read")]),
    case(G, "a_directory_named_like_a_plan_is_unreadable_not_a_crash",
         [mkdir(P), mkdir(f"{P}/task-rows-a32af745.md"), F(A)], ["returned"],
         [equals(ret(0, "found"), True), equals(ret(0, "validated"), False), contains(ret(0, "error"), "could not read")]),
    case(G, "a_plans_dir_that_is_a_file_reports_no_plan",
         [write(f"{CASE}/plans", "this is a file"), F(A, plans_dir=path(f"{CASE}/plans"))], ["returned"], [equals(ret(0), NOT_FOUND)]),
    case(G, "a_successful_read_carries_no_error_key",
         [*plans({"task-rows-a32af745.md": MARKER}), F(A)], ["returned"], [check(ret(0, "error"), "absent")]),
    case(G, "the_gate_wants_both_found_and_validated",
         [*plans({"task-rows-a32af745.md": f"# plan\n{MARKER}", "task-rows-deadbeef.md": "# plan\nno marker"}),
          F(A), F("deadbeef"), F("cafed00d"), *[call("has_validated_plan", result=returned_value(k)) for k in range(3)]],
         ["returned"] * 6, [equals(ret(3), True), equals(ret(4), False), equals(ret(5), False)]),
    case(G, "the_gate_is_closed_for_an_unreadable_plan",
         [*plans({"task-rows-a32af745.md": MARKER}), F(A, read=REFUSE), call("has_validated_plan", result=returned_value(0))],
         ["returned"] * 2, [equals(ret(1), False)]),
    booleans("the_gate_is_closed_for_anything_that_is_not_a_result_dict",
             [(call("has_validated_plan", result=value), False) for value in (None, {}, "found")]),
    case(G, "marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line",
         [write(PLAN, "# plan\n\nstep one\n"), M(path(PLAN))], ["returned"],
         [equals(ret(0), {"path": PLAN, "appended": True}), equals(obs("files", PLAN), f"# plan\n\nstep one\n{MARKER}\n"),
          check(obs("files", PLAN), "matches", value=once(MARKER))],
         observe={"files": [PLAN]}),
    case(G, "marking_a_plan_twice_leaves_the_bytes_identical",
         [write(PLAN, "# plan\n"), M(path(PLAN)), capture("before", CASE, "hash-object", PLAN), M(path(PLAN)),
          capture("after", CASE, "hash-object", PLAN)],
         ["returned"] * 2,
         [equals(ret(1), {"path": PLAN, "appended": False}), same_as(obs("captured", "after"), obs("captured", "before")),
          check(obs("files", PLAN), "matches", value=once(MARKER))],
         observe={"files": [PLAN]}),
    case(G, "a_plan_with_no_trailing_newline_gains_one_before_the_marker",
         [write(PLAN, "# plan\nlast line with no newline"), M(path(PLAN))], ["returned"],
         [equals(obs("files", PLAN), f"# plan\nlast line with no newline\n{MARKER}\n"), lacks(obs("files", PLAN), "newline<!--"),
          check(obs("files", PLAN), "matches", value=last_line(MARKER))],
         observe={"files": [PLAN]}),
    case(G, "a_marked_plan_reads_back_as_validated_through_find_validated_plan",
         [*plans({"2026-09-task-rows-a32af745.md": "# plan\n"}), M(path(f"{P}/2026-09-task-rows-a32af745.md")), F(A)], ["returned"] * 2,
         [equals(ret(1), found_dict("2026-09-task-rows-a32af745.md"))]),
    case(G, "a_relative_plan_path_is_rooted_at_the_worktree",
         [write(f"{CASE}/worktree/docs/superpowers/plans/task-rows-a32af745.md", "# plan\n"), write(PLAN, "# decoy\n"),
          M("docs/superpowers/plans/task-rows-a32af745.md", path(f"{CASE}/worktree"), with_worktree=True)],
         ["returned"],
         [equals(ret(0), {"path": f"{CASE}/worktree/docs/superpowers/plans/task-rows-a32af745.md", "appended": True}),
          contains(obs("files", f"{CASE}/worktree/docs/superpowers/plans/task-rows-a32af745.md"), MARKER),
          equals(obs("files", PLAN), "# decoy\n")],
         observe={"files": [f"{CASE}/worktree/docs/superpowers/plans/task-rows-a32af745.md", PLAN]}),
    *[case(G, f"a_relative_plan_path_without_a_worktree_is_a_caller_bug_{row}",
           [write(PLAN, "# plan\n"), M("docs/superpowers/plans/x.md", worktree, with_worktree=True)], ["raised:ValueError"],
           [contains(err(0, "message"), "worktree"), equals(obs("files", PLAN), "# plan\n")],
           observe={"files": [PLAN]})
      for row, worktree in (("none", None), ("empty", ""), ("blank", "   "))],
    case(G, "a_missing_plan_file_is_not_swallowed", [M(path(f"{CASE}/nothing-here-a32af745.md"))], ["raised:FileNotFoundError"], []),
    case(G, "a_plan_whose_prose_mentions_the_marker_is_left_untouched",
         [write(PLAN, PROSE), M(path(PLAN))], ["returned"],
         [equals(ret(0), {"path": PLAN, "appended": False}), equals(obs("files", PLAN), PROSE),
          check(obs("files", PLAN), "matches", value=once(MARKER))],
         observe={"files": [PLAN]}),
    case(G, "an_empty_plan_becomes_exactly_the_marker_line",
         [write(PLAN, ""), M(path(PLAN))], ["returned"],
         [equals(ret(0), {"path": PLAN, "appended": True}), equals(obs("files", PLAN), f"{MARKER}\n")],
         observe={"files": [PLAN]}),
    case(G, "a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched",
         [write_bytes(PLAN, b"# plan\n\xff\xfe not utf-8\n".hex(" ")), capture("before", CASE, "hash-object", PLAN), M(path(PLAN)),
          capture("after", CASE, "hash-object", PLAN)],
         ["raised:UnicodeDecodeError"], [same_as(obs("captured", "after"), obs("captured", "before"))]),
    case(G, "an_absolute_plan_path_ignores_the_worktree",
         [write(PLAN, "# plan\n"), mkdir(f"{CASE}/elsewhere"), M(path(PLAN), path(f"{CASE}/elsewhere"), with_worktree=True)], ["returned"],
         [equals(ret(0), {"path": PLAN, "appended": True}), contains(obs("files", PLAN), MARKER)],
         observe={"files": [PLAN]}),
    *[case(G, f"an_empty_plan_path_is_a_caller_bug_{row}", [M(plan_path, path(CASE), with_worktree=True)], ["raised:ValueError"],
           [contains(err(0, "message"), "needs a plan_path"), equals(obs("dirs", CASE), [])],
           observe={"dirs": [CASE]})
      for row, plan_path in (("none", None), ("empty", ""), ("blank", "   "))],
]
"""Every plan_check case."""
```

- [ ] **Step 2: Run the recording test to see it fail**

Run: `uv run pytest tests/scenario/test_seam_recordings.py tests/scenario/test_seam_recorder.py -q`
Expected: `test_the_steps_recording_passes_its_checks` fails with
`plan_check.a_plan_matches_when_the_short_id_is_its_final_segment: not answered` (the committed recording does not hold the new cases yet); `test_steps_cases_are_well_formed`
passes.

- [ ] **Step 3: Record the steps seam against the pin**

Run: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 2400 uv run python -m tests.scenario.seam_recorder steps`
Expected: `recorded steps -> .../recordings/seams/steps.json`, exit 0; the pin still clean at `74cc2a0`
(`git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing). A failing case is printed as
`steps: <id>: ...`; debug it with the snippet in "How to work through the tasks" (`GROUP = "plan_check"`).

- [ ] **Step 4: Run the tests to see them pass**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no skips; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add tests/scenario/steps_cases_plan_check.py tests/scenario/recordings/seams/steps.json
git commit -m "test: the plan_check step recorded as a seam

recorded: seam steps (217 cases, of which 41 plan_check, masked, two identical passes), against am 74cc2a0"
```

### Task 8: The docs_commit group recorded

**Files:**
- Modify: `tests/scenario/steps_cases_docs_commit.py` (60 cases)
- Recorded: `tests/scenario/recordings/seams/steps.json`

**Interfaces:**
- Consumes: the builders of `steps_builders` (Task 3), the driver (Task 4).
- Produces: `DOCS_COMMIT_CASES`, the docs_commit cases (committing the documents, the Plan-Hash backfill, ignored documents), carrying the pin's `tests/steps/test_docs_commit.py` in pin line order, first
  `docs_commit.plan_hash_is_the_first_eight_hex_of_the_sha256`. `STEPS_CASES` now holds 277 cases.

- [ ] **Step 1: Write the docs_commit cases** — replace `tests/scenario/steps_cases_docs_commit.py` with:

```python
"""The docs_commit group of the steps seam: one case per test of `am`'s `tests/steps/test_docs_commit.py`."""

import hashlib

from tests.scenario.steps_builders import (
    CASE,
    REC,
    before_answer,
    call,
    capture,
    case,
    check,
    commit,
    contains,
    encoded,
    env,
    equals,
    err,
    git,
    git_runner,
    lacks,
    namespace,
    obs,
    repo,
    ret,
    same_as,
    symlink,
    write,
)

GROUP = "docs_commit"
"""The group every case here belongs to."""

R = f"{CASE}/repo"
"""The case's repository on `main`."""

SPEC = "docs/superpowers/specs/task-commit-the-spec-and-ba15da20.md"
"""The spec's worktree-relative path."""

PLAN = "docs/superpowers/plans/task-commit-the-spec-and-ba15da20.md"
"""The plan's worktree-relative path."""

TITLE = "Commit the spec and plan with the Plan-Hash trailer"
"""The card title the step reads."""

SUBJECT = f"docs: add spec and plan for {TITLE}"
"""The docs commit's subject."""

SPEC_TEXT = "# spec\n\nthe design.\n"
"""The spec's text."""

PLAN_TEXT = "# plan\n\nthe steps.\n<!-- task-pipeline: validated -->\n"
"""The plan's text."""

REWRITTEN = "# plan\n\nrewritten.\n"
"""The plan's text after an edit between two calls."""


def digest_of(text: str) -> str:
    """The first eight hex of the sha256 of `text` encoded as UTF-8."""
    return hashlib.sha256(text.encode()).hexdigest()[:8]


DIGEST = digest_of(PLAN_TEXT)
"""The plan's hash."""

DIGEST2 = digest_of(REWRITTEN)
"""The rewritten plan's hash."""

TRAILER = f"Plan-Hash: {DIGEST}"
"""The trailer line the plan's hash makes."""

OTHER_HASH = "0123abcd"
"""A valid Plan-Hash that is not the plan's."""

DRAFT_AUTHOR = "Draft Author <draft@example.com>"
"""The author of draft A."""

PLAN_HASH_SHAPE = "[0-9a-f]{8}"
"""The shape `reducers.is_plan_hash` accepts."""

NO_CALLS = git_runner(inner="empty", record=True)
"""A runner that runs nothing and records every argv."""

TASK = git(R, "checkout", "-q", "-b", "task", "main")
"""Create and check out `task` from `main`."""


def DOCS(root: str = R) -> list[dict]:
    """Write the spec and the plan under `root`."""
    return [write(f"{root}/{SPEC}", SPEC_TEXT), write(f"{root}/{PLAN}", PLAN_TEXT)]


def CD(runner: dict | None = None, **changes: object) -> dict:
    """`commit_documents` with the test's standard arguments, `changes` applied."""
    args: dict = {"card_details": namespace(title=TITLE), "spec_path": SPEC, "plan_path": PLAN, "worktree": R, "base_branch": "main"}
    args.update(changes)
    return call("commit_documents", runner=runner, **args)


def commit_file(name: str, message: str, author: str | None = None, author_date: str | None = None,
                committer_date: str | None = None, root: str = R) -> list[dict]:
    """Write `name` = `<name>: <message>`, add it, commit it alone with `message`, the author and dates given."""
    if author is None and author_date is None and committer_date is None:
        return [commit(root, name, f"{name}: {message}\n", message)]
    actions = [] if committer_date is None else [env(GIT_COMMITTER_DATE=committer_date)]
    flags = [] if author is None else ["--author", author]
    flags += [] if author_date is None else ["--date", author_date]
    committed = git(root, "commit", "-q", "-m", message, *flags)
    return [*actions, write(f"{root}/{name}", f"{name}: {message}\n"), git(root, "add", "--", name), committed]


def head_sha(name: str, revision: str = "HEAD") -> dict:
    """Capture the full sha of `revision` under `name`."""
    return capture(name, R, "rev-parse", "--verify", revision)


def identity(name: str, revision: str) -> list[dict]:
    """Capture `revision`'s author line as `<name>_author` and its committer line as `<name>_committer`, dates raw."""
    return [
        capture(f"{name}_author", R, "show", "-s", "--date=raw", "--format=%an <%ae> %ad", revision),
        capture(f"{name}_committer", R, "show", "-s", "--date=raw", "--format=%cn <%ce> %cd", revision),
    ]


DRAFTS = [
    TASK,
    *commit_file("drafts/a.md", "draft spec\n\nCo-Authored-By: Claude <noreply@anthropic.com>", author=DRAFT_AUTHOR,
                 author_date="981153306 +0530", committer_date="1015243567 -0700"),
    head_sha("A"),
    *commit_file("drafts/b.md", f"stamped by an earlier plan\n\nPlan-Hash: {OTHER_HASH}", author_date="1049519228 +0100",
                 committer_date="1083827289 +0000"),
    head_sha("B"),
    *commit_file("drafts/c.md", "draft plan", author_date="1118142550 -0300", committer_date="1152317411 +0900"),
    head_sha("C"),
    env(GIT_COMMITTER_DATE="1767225600 +0000"),
    *DOCS(),
]
"""`task` off `main`: unstamped draft A, B stamped by another plan, unstamped draft C, shas captured; documents written."""


def IGN(folder: str = "docs/superpowers/") -> list[dict]:
    """Commit a `.gitignore` ignoring `folder` on the current branch."""
    return [write(f"{R}/.gitignore", f"{folder}\n"), git(R, "add", ".gitignore"), git(R, "commit", "-q", "-m", f"ignore {folder}")]


def branch(name: str, *keys: object, root: str = R) -> list:
    """The path to branch `name`'s commits (newest first) in the observed repository, then `keys`."""
    return obs("repos", root, "branches", name, *keys)


def mine(name: str) -> list:
    """The path to the captured value `name`."""
    return obs("captured", name)


def result(digest: str, committed: bool, *backfilled: str) -> list[dict]:
    """Checks that call 0 returned `digest`, the captured shas `backfilled` in order, and `committed`."""
    checks = [equals(ret(0, "plan_hash"), digest), check(ret(0, "backfilled"), "length", value=len(backfilled))]
    checks += [same_as(ret(0, "backfilled", index), mine(name)) for index, name in enumerate(backfilled)]
    return [*checks, equals(ret(0, "documents_committed"), committed)]


REPOS = {"repos": [R]}
"""Observe the case's repository."""

FORBIDDEN_VERBS = ["-A", "--all", "--amend", "reset", "clean", "push", "rm", "restore", "rebase", "filter-branch", "cherry-pick"]
"""Argv elements the step never passes to git."""

TRAILER_CASES = [
    ("subject_only", "wip", "wip\n\nPlan-Hash: a1b2c3d4\n"),
    ("subject_and_body", "subject\n\nbody line one\nbody line two\n", "subject\n\nbody line one\nbody line two\n\nPlan-Hash: a1b2c3d4\n"),
    ("co_authored_block", "subject\n\nbody\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n",
     "subject\n\nbody\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nPlan-Hash: a1b2c3d4\n"),
    ("extra_trailing_newlines", "subject\n\nbody\n\n\n\n", "subject\n\nbody\n\nPlan-Hash: a1b2c3d4\n"),
    ("prose_with_a_colon", "subject\n\nNote this: the colon is mid-line prose\n",
     "subject\n\nNote this: the colon is mid-line prose\n\nPlan-Hash: a1b2c3d4\n"),
    ("subject_that_looks_like_a_trailer", "fix: the thing", "fix: the thing\n\nPlan-Hash: a1b2c3d4\n"),
]
"""The trailer rule's rows: pin id, message, expected text."""

BAD_ARGUMENTS = [
    ({"plan_path": "docs/superpowers/plans/absent.md"}, "cannot find the plan_path document"),
    ({"spec_path": "docs/superpowers/specs/absent.md"}, "cannot find the spec_path document"),
    ({"spec_path": ""}, "needs a non-empty spec_path"),
    ({"plan_path": "   "}, "needs a non-empty plan_path"),
    ({"plan_path": None}, "needs a path string for plan_path"),
    ({"spec_path": "/etc/passwd"}, "needs a worktree-relative spec_path"),
    ({"plan_path": "/var/absolute-plan.md"}, "needs a worktree-relative plan_path"),
    ({"worktree": "relative/worktree"}, "needs an existing absolute worktree directory"),
    ({"worktree": "/nonexistent/agent-manager-docs-commit"}, "needs an existing absolute worktree directory"),
    ({"card_details": None}, "needs card_details carrying a non-blank"),
    ({"card_details": namespace(title="  ")}, "needs card_details carrying a non-blank"),
    ({"spec_path": "../escape.md"}, "outside the worktree"),
    ({"base_branch": ""}, "needs a non-empty base_branch"),
    ({"base_branch": "   "}, "needs a non-empty base_branch"),
    ({"base_branch": None}, "needs a non-empty base_branch"),
]
"""The bad-argument rows in pin order: overrides, needle."""


ADD_CALL = {"documents_only": 11, "unstamped_drafts": 19}
"""The index of the step's one `add` among its recorded git calls, by scenario."""

UPDATE_REF_CALL = 18
"""The index of the backfill's one `update-ref` among the step's recorded git calls in the drafts scenario."""


def forbidden_verbs(scenario: str) -> dict:
    """The forbidden-verb case for `scenario` (`documents_only` or `unstamped_drafts`)."""
    setup = DRAFTS if scenario == "unstamped_drafts" else DOCS()
    checks = [
        check(obs("all_git_calls"), "differs", value=[]),
        check(obs("all_git_calls"), "each_lacks", value=FORBIDDEN_VERBS),
        check(obs("all_git_calls"), "count_containing", value=["add"], count=1),
        equals(obs("all_git_calls", ADD_CALL[scenario]), ["-C", R, "add", "--", SPEC, PLAN]),
        check(obs("all_git_calls"), "count_containing", value=["checkout", "-f"], count=0),
    ]
    if scenario == "unstamped_drafts":
        checks.append(check(obs("all_git_calls"), "count_containing", value=["update-ref"], count=1))
    return case(GROUP, f"the_step_runs_no_forbidden_git_verb_{scenario}", [repo(R), *setup, CD(runner=REC)], ["returned"], checks)


def untouched(name: str, setup: list[dict], **changes: object) -> dict:
    """A case whose branch the backfill must leave alone: no backfill, the old tip under the docs commit."""
    do = [repo(R), *setup, *DOCS(), head_sha("old_tip"), CD(**changes), head_sha("parent", "HEAD~1")]
    checks = [equals(ret(0, "backfilled"), []), same_as(mine("parent"), mine("old_tip")), equals(obs("trees", R, "head"), SUBJECT)]
    return case(GROUP, name, do, ["returned"], checks, observe={"trees": [R], **REPOS})


def ignored_hashed(source: str) -> dict:
    """The ignored-documents case for `source` (`gitignore` or `exclude`)."""
    rule = IGN() if source == "gitignore" else [write(f"{R}/.git/info/exclude", "docs/superpowers/\n")]
    do = [
        repo(R), *rule, *DOCS(), head_sha("head"), capture("porcelain", R, "status", "--porcelain", "--untracked-files=all", raw=True),
        CD(), capture("porcelain_after", R, "status", "--porcelain", "--untracked-files=all", raw=True),
        capture("cached", R, "diff", "--cached", "--name-only", raw=True),
    ]
    checks = [
        equals(ret(0), {"plan_hash": DIGEST, "backfilled": [], "documents_committed": False}),
        same_as(obs("trees", R, "sha"), mine("head")),
        same_as(mine("porcelain_after"), mine("porcelain")),
        equals(mine("cached"), ""),
        equals(obs("exists", f"{R}/{SPEC}"), True),
        equals(obs("exists", f"{R}/{PLAN}"), True),
    ]
    observe = {"trees": [R], "exists": [f"{R}/{SPEC}", f"{R}/{PLAN}"]}
    return case(GROUP, f"ignored_documents_are_hashed_but_not_committed_{source}", do, ["returned"], checks, observe=observe)


def one_ignored(ignored: str) -> dict:
    """The case where git ignores only the `ignored` document (`spec` or `plan`)."""
    folder = "docs/superpowers/specs/" if ignored == "spec" else "docs/superpowers/plans/"
    expected, other = (SPEC, PLAN) if ignored == "spec" else (PLAN, SPEC)
    do = [
        repo(R), *IGN(folder), TASK, *commit_file("draft.txt", "unstamped draft"), *DOCS(), head_sha("head"), CD(runner=REC),
        capture("cached", R, "diff", "--cached", "--name-only", raw=True),
    ]
    checks = [
        equals(err(0, "attributes", "ignored"), expected),
        equals(err(0, "attributes", "tracked"), other),
        contains(err(0, "message"), expected),
        contains(err(0, "message"), other),
        check(obs("all_git_calls"), "count_containing", value=["add"], count=0),
        check(obs("all_git_calls"), "count_containing", value=["update-ref"], count=0),
        same_as(obs("trees", R, "sha"), mine("head")),
        equals(mine("cached"), ""),
    ]
    return case(GROUP, f"only_one_ignored_document_raises_before_any_add_{ignored}", do, ["raised:PartlyIgnoredDocumentsError"], checks,
                observe={"trees": [R]})


def task_worktree(row: str) -> dict:
    """The linked-worktree case, the documents ignored on `main` (`ignored`) or tracked (`tracked`)."""
    wt = f"{CASE}/worktrees/task"
    rule = IGN() if row == "ignored" else []
    do = [
        repo(R), *rule, git(R, "worktree", "add", "-q", "-b", "task", wt, "main"), *DOCS(wt),
        capture("before", wt, "rev-list", "--count", "main..HEAD"), CD(worktree=wt),
        capture("after", wt, "rev-list", "--count", "main..HEAD"),
        capture("status", wt, "status", "--porcelain", "--untracked-files=all", raw=True),
    ]
    checks = [equals(ret(0, "plan_hash"), DIGEST), equals(ret(0, "backfilled"), [])]
    checks.append(equals(ret(0, "documents_committed"), row == "tracked"))
    if row == "ignored":
        checks += [equals(mine("after"), "0"), same_as(mine("before"), mine("after")), equals(mine("status"), "")]
    else:
        checks += [
            equals(mine("after"), "1"),
            check(branch("task", 0, "message"), "ends_with", value=f"\n{TRAILER}"),
            equals(branch("task", 0, "files"), sorted([SPEC, PLAN])),
        ]
    return case(GROUP, f"a_task_worktree_commits_the_documents_only_when_git_tracks_them_{row}", do, ["returned"], checks, observe=REPOS)


DOCS_COMMIT_CASES: list[dict] = [
    case(GROUP, "plan_hash_is_the_first_eight_hex_of_the_sha256",
         [call("plan_hash", content=encoded("# plan\n\n<!-- task-pipeline: validated -->\n"))], ["returned"],
         [equals(ret(0), digest_of("# plan\n\n<!-- task-pipeline: validated -->\n"))]),
    case(GROUP, "plan_hash_has_the_shape_the_reducer_accepts", [call("plan_hash", content=encoded("anything at all"))], ["returned"],
         [check(ret(0), "length", value=8), check(ret(0), "matches", value="[^A-Z]*"), check(ret(0), "matches", value=PLAN_HASH_SHAPE)]),
    case(GROUP, "plan_hash_changes_when_one_byte_of_the_plan_changes",
         [call("plan_hash", content=encoded("# plan\n\nbody\n")),
          call("plan_hash", content=encoded("# plan\n\nbody\n<!-- task-pipeline: validated -->\n")),
          call("plan_hash", content=encoded("a")), call("plan_hash", content=encoded("b"))],
         ["returned"] * 4, [check(ret(0), "differs_from", other=ret(1)), check(ret(2), "differs_from", other=ret(3))]),
    *[case(GROUP, f"trailer_rule_{row}", [call("with_trailer", message=message, digest="a1b2c3d4")], ["returned"],
           [equals(ret(0), expected)])
      for row, message, expected in TRAILER_CASES],
    case(GROUP, "the_step_makes_one_commit_whose_subject_and_trailer_are_exact", [repo(R), *DOCS(), CD()], ["returned"],
         [check(branch("main"), "length", value=2), check(branch("main", 0, "message"), "starts_with", value=f"{SUBJECT}\n"),
          check(branch("main", 0, "message"), "ends_with", value=f"\nPlan-Hash: {DIGEST}"), equals(ret(0, "plan_hash"), DIGEST)],
         observe=REPOS),
    case(GROUP, "the_returned_hash_is_the_hash_of_the_plan_file_on_disk", [repo(R), *DOCS(), CD()], ["returned"],
         [equals(ret(0), {"plan_hash": DIGEST, "backfilled": [], "documents_committed": True}),
          check(ret(0, "plan_hash"), "matches", value=PLAN_HASH_SHAPE)]),
    case(GROUP, "only_the_two_declared_documents_are_committed",
         [repo(R), *DOCS(), write(f"{R}/stray.txt", "not mine\n"), write(f"{R}/README.md", "edited by somebody else\n"), CD(),
          capture("porcelain", R, "status", "--porcelain", raw=True)], ["returned"],
         [equals(branch("main", 0, "files"), sorted([SPEC, PLAN])), contains(mine("porcelain"), "stray.txt"),
          contains(mine("porcelain"), "README.md")], observe=REPOS),
    case(GROUP, "an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit",
         [repo(R), *DOCS(), write(f"{R}/README.md", "staged by somebody else\n"), git(R, "add", "README.md"), CD(),
          capture("cached", R, "diff", "--cached", "--name-only", raw=True)], ["returned"],
         [equals(branch("main", 0, "files"), sorted([SPEC, PLAN])), contains(mine("cached"), "README.md")], observe=REPOS),
    forbidden_verbs("documents_only"),
    forbidden_verbs("unstamped_drafts"),
    case(GROUP, "a_second_call_commits_nothing_and_returns_the_same_hash",
         [repo(R), *DOCS(), CD(), capture("after_first", R, "rev-list", "--count", "HEAD"), CD(),
          capture("after_second", R, "rev-list", "--count", "HEAD")], ["returned"] * 2,
         [same_as(ret(1), ret(0)), same_as(mine("after_second"), mine("after_first"))]),
    case(GROUP, "a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash",
         [repo(R), *DOCS(), CD(), write(f"{R}/{PLAN}", REWRITTEN), capture("after_first", R, "rev-list", "--count", "HEAD"), CD(),
          capture("after_second", R, "rev-list", "--count", "HEAD")], ["returned"] * 2,
         [check(ret(1, "plan_hash"), "differs_from", other=ret(0, "plan_hash")), equals(mine("after_first"), "2"),
          equals(mine("after_second"), "3"), equals(ret(1, "plan_hash"), DIGEST2),
          check(branch("main", 0, "message"), "ends_with", value=f"\nPlan-Hash: {DIGEST2}")], observe=REPOS),
    case(GROUP, "documents_committed_without_a_trailer_raise_instead_of_lying",
         [repo(R), *DOCS(), git(R, "add", "--", SPEC, PLAN), git(R, "commit", "-m", "docs: committed by a human, untagged"), CD()],
         ["raised:UntaggedDocumentsError"],
         [equals(err(0, "attributes", "plan_hash"), DIGEST), contains(err(0, "message"), DIGEST), contains(err(0, "message"), SPEC),
          contains(err(0, "message"), PLAN), check(branch("main"), "length", value=2)], observe=REPOS),
    *[case(GROUP, f"a_bad_argument_raises_value_error_before_any_git_runs_overrides{index}",
           [repo(R), *DOCS(), CD(runner=NO_CALLS, **overrides)], ["raised:ValueError"],
           [contains(err(0, "message"), needle), equals(obs("git_calls", "0"), [])])
      for index, (overrides, needle) in enumerate(BAD_ARGUMENTS)],
    case(GROUP, "a_document_path_resolving_outside_the_worktree_is_refused",
         [repo(R), *DOCS(), write(f"{CASE}/escape.md", "# not in the worktree\n"), CD(runner=NO_CALLS, spec_path="../escape.md")],
         ["raised:ValueError"],
         [contains(err(0, "message"), "outside the worktree"), contains(err(0, "message"), f"{CASE}/escape.md"),
          equals(obs("git_calls", "0"), [])]),
    case(GROUP, "a_worktree_reached_through_a_symlink_still_works",
         [repo(R), *DOCS(), symlink(f"{CASE}/link-to-repo", R), CD(worktree=f"{CASE}/link-to-repo")], ["returned"],
         [check(ret(0, "plan_hash"), "matches", value=PLAN_HASH_SHAPE), check(branch("main"), "length", value=2)], observe=REPOS),
    case(GROUP, "unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched",
         [repo(R), *DRAFTS, head_sha("main_before", "main"), head_sha("old_tip"),
          capture("b_message", R, "show", "-s", "--format=%B", "<captured:B>"),
          *identity("a", "<captured:A>"), *identity("b", "<captured:B>"), *identity("c", "<captured:C>"), CD(),
          capture("diff", R, "diff", "<captured:old_tip>", "task~1", raw=True)],
         ["returned"],
         [*result(DIGEST, True, "A", "C"),
          check(branch("task"), "length", value=5),
          check(branch("task", 3, "message"), "ends_with", value=f"\n{TRAILER}"),
          check(branch("task", 1, "message"), "ends_with", value=f"\n{TRAILER}"),
          equals(branch("task", 3, "message"), f"draft spec\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n{TRAILER}"),
          equals(branch("task", 1, "message"), f"draft plan\n\n{TRAILER}"),
          same_as(branch("task", 2, "message"), mine("b_message")),
          lacks(branch("task", 2, "message"), DIGEST),
          check(branch("task", 2, "sha"), "differs_from", other=mine("B")),
          equals(mine("diff"), ""),
          same_as(branch("task", 3, "author"), mine("a_author")), same_as(branch("task", 3, "committer"), mine("a_committer")),
          same_as(branch("task", 2, "author"), mine("b_author")), same_as(branch("task", 2, "committer"), mine("b_committer")),
          same_as(branch("task", 1, "author"), mine("c_author")), same_as(branch("task", 1, "committer"), mine("c_committer")),
          equals(mine("a_author"), "Draft Author <draft@example.com> 981153306 +0530"),
          check(mine("a_committer"), "ends_with", value=" 1015243567 -0700"),
          check(mine("b_author"), "ends_with", value=" 1049519228 +0100"),
          check(mine("b_committer"), "ends_with", value=" 1083827289 +0000"),
          check(mine("c_author"), "ends_with", value=" 1118142550 -0300"),
          check(mine("c_committer"), "ends_with", value=" 1152317411 +0900"),
          check(branch("task", 0, "message"), "starts_with", value=f"{SUBJECT}\n"),
          check(branch("task", 0, "message"), "ends_with", value=f"\n{TRAILER}"),
          same_as(branch("main", 0, "sha"), mine("main_before"))],
         observe=REPOS),
    case(GROUP, "a_branch_with_nothing_unstamped_is_left_exactly_as_it_was",
         [repo(R), TASK, *DOCS(), *commit_file("a.txt", f"current\n\nPlan-Hash: {DIGEST}"),
          *commit_file("b.txt", f"earlier\n\nPlan-Hash: {OTHER_HASH}"), head_sha("old_tip", "task"),
          capture("before", R, "rev-list", "--reverse", "main..HEAD"), CD(), head_sha("parent", "HEAD~1"),
          capture("after", R, "rev-list", "--reverse", "main..HEAD~1")], ["returned"],
         [equals(ret(0, "backfilled"), []), same_as(mine("parent"), mine("old_tip")), same_as(mine("after"), mine("before"))]),
    case(GROUP, "commits_below_the_first_unstamped_keep_their_shas",
         [repo(R), TASK, *commit_file("s.txt", f"stamped\n\nPlan-Hash: {OTHER_HASH}"), head_sha("stamped"),
          *commit_file("u.txt", "unstamped"), head_sha("unstamped"), *DOCS(), CD()], ["returned"],
         [*result(DIGEST, True, "unstamped"), check(branch("task"), "length", value=4), same_as(branch("task", 2, "sha"), mine("stamped")),
          check(branch("task", 1, "sha"), "differs_from", other=mine("unstamped"))], observe=REPOS),
    case(GROUP, "drafts_that_already_hold_the_documents_are_stamped_instead_of_raising",
         [repo(R), TASK, *DOCS(), git(R, "add", "--", SPEC, PLAN), git(R, "commit", "-q", "-m", "docs: drafts committed by the role"),
          head_sha("draft"), capture("before", R, "rev-list", "--count", "HEAD"), CD(), capture("after", R, "rev-list", "--count", "HEAD")],
         ["returned"],
         [*result(DIGEST, True, "draft"), same_as(mine("after"), mine("before")),
          check(branch("task", 0, "message"), "ends_with", value=f"\n{TRAILER}")], observe=REPOS),
    case(GROUP, "the_backfill_leaves_index_and_worktree_as_they_were",
         [repo(R), TASK, *commit_file("notes.txt", "unstamped draft"), head_sha("unstamped"), *DOCS(),
          write(f"{R}/README.md", "staged by somebody else\n"), git(R, "add", "README.md"), write(f"{R}/notes.txt", "edited, not staged\n"),
          capture("before", R, "status", "--porcelain", "--untracked-files=all", raw=True), CD(),
          capture("after", R, "status", "--porcelain", "--untracked-files=all", raw=True)], ["returned"],
         [contains(mine("before"), f"?? {SPEC}\n"), contains(mine("before"), f"?? {PLAN}\n"),
          *result(DIGEST, True, "unstamped"),
          equals(mine("before"), f"M  README.md\n M notes.txt\n?? {PLAN}\n?? {SPEC}\n"),
          equals(mine("after"), "M  README.md\n M notes.txt\n"),
          contains(mine("after"), "M  README.md\n"), contains(mine("after"), " M notes.txt\n"),
          equals(branch("task", 0, "files"), sorted([SPEC, PLAN]))], observe=REPOS),
    case(GROUP, "a_second_call_after_a_backfill_is_a_no_op",
         [repo(R), *DRAFTS, CD(), head_sha("head"), CD()], ["returned"] * 2,
         [check(ret(0, "backfilled"), "differs", value=[]),
          equals(ret(1, "backfilled"), []), same_as(ret(1, "plan_hash"), ret(0, "plan_hash")), equals(ret(1, "documents_committed"), True),
          check(ret(1), "keys", value=["backfilled", "documents_committed", "plan_hash"]),
          same_as(obs("trees", R, "sha"), mine("head"))], observe={"trees": [R]}),
    case(GROUP, "the_backfill_moves_the_ref_once_and_records_it_in_the_reflog",
         [repo(R), *DRAFTS, head_sha("old_tip"), CD(runner=REC)], ["returned"],
         [check(obs("all_git_calls"), "count_containing", value=["update-ref"], count=1),
          check(obs("all_git_calls"), "count_containing", value=["update-ref", "refs/heads/task"], count=1),
          same_as(obs("all_git_calls", UPDATE_REF_CALL, -1), mine("old_tip")),
          check(obs("reflogs", f"{R} refs/heads/task"), "has_item", where={"message": f"docs_commit: backfill Plan-Hash {DIGEST}"}),
          same_as(obs("reflogs", f"{R} refs/heads/task", 2, "sha"), mine("old_tip"))],
         observe={"reflogs": [[R, "refs/heads/task"]]}),
    case(GROUP, "a_malformed_plan_hash_does_not_count_as_stamped",
         [repo(R), TASK, *commit_file("m.txt", "draft\n\nPlan-Hash: zzz"), head_sha("malformed"), *DOCS(), CD()], ["returned"],
         [*result(DIGEST, True, "malformed"), check(branch("task"), "length", value=3),
          contains(branch("task", 1, "message"), "\nPlan-Hash: zzz\n"),
          check(branch("task", 1, "message"), "ends_with", value=f"\n{TRAILER}")],
         observe=REPOS),
    case(GROUP, "a_branch_moved_meanwhile_makes_the_update_ref_refuse",
         [repo(R), *DRAFTS,
          CD(runner=git_runner(answers=(before_answer(["update-ref"], [git(R, "commit", "-q", "--allow-empty", "-m", "racer")]),)))],
         ["raised:GitError"], [equals(branch("task", 0, "message"), "racer")], observe=REPOS),
    untouched("a_merge_commit_in_range_leaves_the_branch_untouched",
              [TASK, *commit_file("x.txt", "unstamped on task"), git(R, "checkout", "-q", "-b", "side", "main"),
               *commit_file("y.txt", "unstamped on side"), git(R, "checkout", "-q", "task"),
               git(R, "merge", "-q", "--no-ff", "side", "-m", "merge side"), *commit_file("u.txt", "unstamped after the merge")]),
    untouched("a_root_commit_in_range_leaves_the_branch_untouched",
              [git(R, "checkout", "-q", "--orphan", "task"), *commit_file("orphan.txt", "unstamped root")]),
    untouched("an_unresolvable_base_leaves_the_branch_untouched", [TASK, *commit_file("u.txt", "unstamped")], base_branch="no-such-branch"),
    case(GROUP, "a_detached_head_leaves_the_branch_untouched",
         [repo(R), TASK, *commit_file("u.txt", "unstamped"), git(R, "checkout", "-q", "--detach", "task"), *DOCS(), head_sha("old_tip"),
          CD(),
          head_sha("parent", "HEAD~1")], ["returned"],
         [equals(ret(0, "backfilled"), []), same_as(mine("parent"), mine("old_tip")), equals(obs("trees", R, "head"), SUBJECT),
          same_as(branch("task", 0, "sha"), mine("old_tip"))], observe={"trees": [R], **REPOS}),
    case(GROUP, "commits_reachable_from_origin_base_are_never_rewritten",
         [repo(R), git(R, "checkout", "-q", "-b", "upstream", "main"), *commit_file("u0.txt", "unstamped upstream commit"), head_sha("u0"),
          git(R, "update-ref", "refs/remotes/origin/main", "<captured:u0>"), git(R, "checkout", "-q", "-b", "task", "upstream"),
          *commit_file("u1.txt", "unstamped task commit"), head_sha("u1"), *DOCS(), CD()], ["returned"],
         [*result(DIGEST, True, "u1"), same_as(branch("task", 2, "sha"), mine("u0")),
          check(branch("task", 1, "message"), "ends_with", value=f"\n{TRAILER}"), lacks(branch("task", 2, "message"), TRAILER)],
         observe=REPOS),
    case(GROUP, "a_signed_commit_is_rewritten_unsigned",
         [repo(R), TASK, *commit_file("before.txt", "unstamped before the signed one"), head_sha("base"),
          head_sha("tree", "HEAD^{tree}"),
          write(f"{CASE}/signed-commit",
                "tree <captured:tree>\nparent <captured:base>\nauthor Signer <signer@example.com> 1000000000 +0200\n"
                "committer Signer <signer@example.com> 1000000000 +0200\ngpgsig -----BEGIN PGP SIGNATURE-----\n \n"
                " not-a-real-signature\n -----END PGP SIGNATURE-----\n\nsigned draft\n"),
          git(R, "hash-object", "-t", "commit", "-w", f"{CASE}/signed-commit", capture="signed"),
          git(R, "update-ref", "refs/heads/task", "<captured:signed>"), *DOCS(), CD(),
          capture("rewritten", R, "cat-file", "commit", "task~1", raw=True)], ["returned"],
         [*result(DIGEST, True, "base", "signed"), check(branch("task"), "length", value=4),
          equals(branch("task", 1, "signed"), False),
          lacks(mine("rewritten"), "gpgsig"), lacks(mine("rewritten"), "not-a-real-signature"),
          contains(mine("rewritten"), "author Signer <signer@example.com> 1000000000 +0200\n"),
          check(branch("task", 1, "message"), "ends_with", value=f"\n{TRAILER}")], observe=REPOS),
    ignored_hashed("gitignore"),
    ignored_hashed("exclude"),
    case(GROUP, "ignored_documents_run_no_add_and_no_commit", [repo(R), *IGN(), *DOCS(), CD(runner=REC)], ["returned"],
         [check(obs("all_git_calls"), "count_containing", value=["check-ignore"], count=2),
          check(obs("all_git_calls"), "each_lacks", value=["add", "commit"])]),
    case(GROUP, "ignored_documents_still_get_their_drafts_backfilled", [repo(R), *IGN(), *DRAFTS, CD()], ["returned"],
         [*result(DIGEST, False, "A", "C"), check(branch("task"), "length", value=5),
          check(branch("task", 2, "message"), "ends_with", value=f"\n{TRAILER}"),
          check(branch("task", 1, "message"), "ends_with", value=f"\nPlan-Hash: {OTHER_HASH}"),
          check(branch("task", 0, "message"), "ends_with", value=f"\n{TRAILER}")], observe=REPOS),
    case(GROUP, "ignored_documents_with_no_tagged_commit_do_not_raise",
         [repo(R), *IGN(), TASK, *DOCS(), CD(), capture("range", R, "rev-list", "main..HEAD", raw=True)], ["returned"],
         [equals(ret(0, "documents_committed"), False), equals(mine("range"), "")]),
    case(GROUP, "ignored_documents_track_a_plan_edited_between_runs",
         [repo(R), *IGN(), *DOCS(), CD(), head_sha("head"), write(f"{R}/{PLAN}", REWRITTEN), CD()], ["returned"] * 2,
         [equals(ret(1, "plan_hash"), DIGEST2), check(ret(1, "plan_hash"), "differs_from", other=ret(0, "plan_hash")),
          equals(ret(1, "documents_committed"), False), same_as(obs("trees", R, "sha"), mine("head"))], observe={"trees": [R]}),
    one_ignored("spec"),
    one_ignored("plan"),
    task_worktree("ignored"),
    task_worktree("tracked"),
]
"""Every docs_commit case, in the pin test file's line order."""
```

- [ ] **Step 2: Run the recording test to see it fail**

Run: `uv run pytest tests/scenario/test_seam_recordings.py tests/scenario/test_seam_recorder.py -q`
Expected: `test_the_steps_recording_passes_its_checks` fails with
`docs_commit.plan_hash_is_the_first_eight_hex_of_the_sha256: not answered` (the committed recording does not hold the new cases yet); `test_steps_cases_are_well_formed`
passes.

- [ ] **Step 3: Record the steps seam against the pin**

Run: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 2400 uv run python -m tests.scenario.seam_recorder steps`
Expected: `recorded steps -> .../recordings/seams/steps.json`, exit 0; the pin still clean at `74cc2a0`
(`git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing). A failing case is printed as
`steps: <id>: ...`; debug it with the snippet in "How to work through the tasks" (`GROUP = "docs_commit"`).

- [ ] **Step 4: Run the tests to see them pass**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no skips; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add tests/scenario/steps_cases_docs_commit.py tests/scenario/recordings/seams/steps.json
git commit -m "test: the docs_commit step recorded as a seam

recorded: seam steps (277 cases, of which 60 docs_commit, masked, two identical passes), against am 74cc2a0"
```

### Task 9: The integrate group recorded

**Files:**
- Modify: `tests/scenario/steps_cases_integrate.py` (57 cases)
- Recorded: `tests/scenario/recordings/seams/steps.json`

**Interfaces:**
- Consumes: the builders of `steps_builders` (Task 3), the driver (Task 4).
- Produces: `INTEGRATE_CASES`, the integrate cases (`merge_tip`, `measure_merge`, `merge_completed_gate`), carrying the pin's `tests/steps/test_integrate.py` in pin line order, first
  `integrate.bad_arguments_raise_before_any_git_invocation_empty_tip`. `STEPS_CASES` now holds 334 cases.

- [ ] **Step 1: Write the integrate cases** — replace `tests/scenario/steps_cases_integrate.py` with:

```python
"""The integrate group of the steps seam: one case per test of `am`'s `tests/steps/test_integrate.py`, in pin line order."""

from tests.scenario.steps_builders import (
    CASE,
    REC,
    bare,
    call,
    capture,
    case,
    check,
    commit,
    contains,
    equals,
    err,
    error_answer,
    git,
    git_runner,
    lacks,
    mkdir,
    obs,
    path,
    repo,
    ret,
    same_as,
    write,
    write_bytes,
)

R = f"{CASE}/repo"
"""The repository under integration."""

W = f"{CASE}/integrate-wt"
"""The integration worktree `merge_tip` makes."""

ORIGIN = f"{CASE}/origin.git"
"""The bare origin of row 241."""

SOLO = f"{CASE}/solo"
"""The single-commit repository of row 779."""

BRANCH = "m5-integrate"
"""The integration branch."""

MARKED = "<<<<<<< ours\nkept\n=======\ntheirs\n>>>>>>> m5/story-b\n"
"""A file body holding both conflict-marker lines."""

RESOLVED = {"resolved": True, "files": ["a.js"], "summary": "kept both sides"}
"""What a resolver that claims success returns."""

FORBIDDEN_TOKENS = ["reset", "clean", "commit", "push", "prune", "--abort", "update-ref", "branch"]
"""Tokens no recorded git call may hold."""

READ_ONLY = "rev-parse|status|diff"
"""The subcommands a measuring git call may run."""


def no_merge_dict(merged: str, created: bool = False) -> dict:
    """The result of a tip already merged."""
    return {"created": created, "conflict": False, "files": [], "merged": merged, "already_merged": True, "detail": ""}


def S0() -> list[dict]:
    """A repository on `main` holding README.md, a.js and b.js."""
    return [repo(R), commit(R, "a.js", "shared line\n"), commit(R, "b.js", "shared line\n")]


def tip(branch: str, files: dict[str, str], capture_as: str | None = None) -> list[dict]:
    """Cut `branch` from main in a throwaway worktree, commit `files` as `work on <branch>`, remove the worktree."""
    scratch = f"{CASE}/scratch-{branch.replace('/', '-')}"
    actions = [git(R, "worktree", "add", scratch, "-b", branch, "main")]
    for name, body in files.items():
        actions += [write(f"{scratch}/{name}", body), git(scratch, "add", name)]
    actions.append(git(scratch, "commit", "-m", f"work on {branch}"))
    if capture_as is not None:
        actions.append(capture(capture_as, scratch, "rev-parse", "HEAD"))
    actions.append(git(R, "worktree", "remove", scratch))
    return actions


def M(tip_ref: str, runner: dict | None = None, worktree: object = W) -> dict:
    """`merge_tip` of `tip_ref` into the integration branch, from `main`."""
    return call("merge_tip", runner=runner, repo_dir=R, worktree=worktree, integration_branch=BRANCH, base_branch="main", tip=tip_ref)


def LC(runner: dict | None = None) -> list[dict]:
    """Merge story-a cleanly, then story-b onto the same line (a conflict); story-b's sha captured as `tip_b`."""
    return [
        *tip("m5/story-a", {"a.js": "from story a\n"}),
        *tip("m5/story-b", {"a.js": "from story b\n"}, capture_as="tip_b"),
        M("m5/story-a"),
        M("m5/story-b", runner),
    ]


def MC(files: dict[str, str]) -> list[dict]:
    """Merge a story-a tip carrying `files` into a fresh integration worktree."""
    return [*tip("m5/story-a", files), M("m5/story-a")]


def merged_cleanly(index: int) -> list[dict]:
    """The checks `_merged_cleanly` makes on its merge, call `index`."""
    return [equals(ret(index, "conflict"), False), equals(ret(index, "already_merged"), False)]


def left_a_conflict(index: int) -> list[dict]:
    """The check `_leave_a_conflict` makes on its conflicting merge, call `index`."""
    return [equals(ret(index, "conflict"), True)]


BEFORE = capture("main", R, "rev-parse", "refs/heads/main")
"""The base's sha, captured where the pin takes `before`."""


def BASE() -> list[dict]:
    """The pin's `_base_state` unchanged: main's sha, main checked out, a clean checkout, no remote refs."""
    return [
        same_as(obs("repos", R, "branches", "main", 0, "sha"), obs("captured", "main")),
        equals(obs("repos", R, "head"), "main"),
        equals(obs("trees", R, "status"), ""),
        equals(obs("repos", R, "refs"), []),
    ]


def parents(first: str, second: str) -> list[dict]:
    """Capture the integration worktree's HEAD parents as `p1` and `p2`."""
    return [capture(first, W, "rev-parse", "HEAD^1"), capture(second, W, "rev-parse", "HEAD^2")]


def two_parents(subjects: list[str], first: str, second: str) -> list[dict]:
    """The merge commit has exactly the parents `subjects`, whose shas are the captures `first` and `second`."""
    return [
        equals(obs("repos", R, "branches", BRANCH, 0, "parents"), subjects),
        same_as(obs("captured", "p1"), obs("captured", first)),
        same_as(obs("captured", "p2"), obs("captured", second)),
    ]


def NO_FORBIDDEN() -> list[dict]:
    """No recorded git call holds a forbidden token, a forced checkout or a worktree removal."""
    return [
        check(obs("all_git_calls"), "each_lacks", value=FORBIDDEN_TOKENS),
        check(obs("all_git_calls"), "count_containing", value=["checkout", "-f"], count=0),
        check(obs("all_git_calls"), "count_containing", value=["worktree", "remove"], count=0),
    ]


def ROG(count: int, where: str = W) -> list[dict]:
    """The `count` recorded calls all ask `where` a read-only question, and none is forbidden."""
    checks = [check(obs("all_git_calls"), "length", value=count)]
    for index in range(count):
        checks += [
            check(obs("all_git_calls", index), "starts_with", value=["-C", where]),
            check(obs("all_git_calls", index, 2), "matches", value=READ_ONLY),
        ]
    return checks + NO_FORBIDDEN()


def seen(trees: tuple[str, ...] = (W,), base: bool = True, **more: list) -> dict:
    """An `observe` with the base's repository and checkout, `trees`, and `more`."""
    wanted: dict = {"trees": ([R] if base else []) + list(trees), **more}
    if base:
        wanted["repos"] = [R]
    return wanted


def gate(result: object, runner: dict | None = None, worktree: str = W) -> dict:
    """`merge_completed_gate(result, worktree)`."""
    return call("merge_completed_gate", runner=runner, result=result, worktree=worktree)


def measure(worktree: object = W, runner: dict | None = None) -> dict:
    """`measure_merge(worktree)`."""
    return call("measure_merge", runner=runner, worktree=worktree)


BAD_ARGUMENTS = [
    ("empty_tip", {"tip": ""}, "non-empty tip ref"),
    ("blank_tip", {"tip": "   "}, "non-empty tip ref"),
    ("none_tip", {"tip": None}, "non-empty tip ref"),
    ("empty_integration_branch", {"integration_branch": ""}, "integration_branch"),
    ("none_integration_branch", {"integration_branch": None}, "integration_branch"),
    ("blank_base_branch", {"base_branch": "   "}, "base_branch"),
    ("relative_worktree", {"worktree": "relative/wt"}, "absolute path for worktree"),
    ("relative_repo_dir", {"repo_dir": "relative/repo"}, "absolute path for repo_dir"),
]
"""Row 185: id, override, needle."""

MARKER_BODIES = [
    ("both_markers", MARKED, True),
    ("both_markers_crlf", "<<<<<<< ours\r\nkept\r\n>>>>>>> theirs\r\n", True),
    ("markdown_underline_only", "Title\n=======\n\nBody text.\n", False),
    ("opening_only", "<<<<<<< only the opening marker\n", False),
    ("closing_only", ">>>>>>> only the closing marker\n", False),
    ("markers_mid_line", "text <<<<<<< mid-line\ntext >>>>>>> mid-line\n", False),
    ("markers_without_the_space", "<<<<<<<no-space\n>>>>>>>no-space\n", False),
]
"""Row 711: id, body, marked."""

UNUSUAL_NAMES = [("my_notes_md", "my notes.md"), ("cafe_md", "café.md"), ("say_hi_md", 'say "hi".md')]
"""Row 739: id, file name."""

DIRTY_PATHS = [("untracked", "scratch.txt"), ("modified", "b.js")]
"""Row 837: id, path."""

OTHER_FAILURES = [("status_exit_1", "status", 1), ("diff_exit_1", "diff", 1), ("first_parent_probe_exit_128", "HEAD^1", 128)]
"""Row 966: id, token, exit code."""


def bad_argument(name: str, override: dict, needle: str) -> dict:
    """Row 185: `merge_tip` with one bad argument raises before any git call."""
    args = {"repo_dir": "/abs/repo", "worktree": "/abs/wt", "integration_branch": BRANCH, "base_branch": "main", "tip": "m5/story-a"}
    args.update(override)
    return case(
        "integrate",
        f"bad_arguments_raise_before_any_git_invocation_{name}",
        [call("merge_tip", runner=git_runner(inner="empty", record=True), **args)],
        ["raised:ValueError"],
        [contains(err(0, "message"), needle), equals(obs("all_git_calls"), [])],
    )


def marked_body(name: str, body: str, marked: bool) -> dict:
    """Row 711: a touched file is marked only with both marker lines."""
    return case(
        "integrate",
        f"a_touched_file_is_marked_only_with_both_marker_lines_{name}",
        [*S0(), BEFORE, *MC({"notes.md": body}), measure()],
        ["returned", "returned"],
        [
            *merged_cleanly(0),
            equals(ret(1, "marked_files"), ["notes.md"] if marked else []),
            equals(ret(1, "merge_in_progress"), False),
            equals(ret(1, "status"), ""),
            *BASE(),
        ],
        seen(),
    )


def unusual_name(name: str, file_name: str) -> dict:
    """Row 739: a touched file with an unusual name is read by its real name."""
    return case(
        "integrate",
        f"a_touched_file_with_an_unusual_name_is_read_by_its_real_name_{name}",
        [*S0(), BEFORE, *MC({file_name: MARKED}), measure()],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1, "marked_files"), [file_name]), *BASE()],
        seen(),
    )


def dirty_tree(name: str, dirty: str) -> dict:
    """Row 837: the gate fails a finished merge with a dirty tree."""
    return case(
        "integrate",
        f"the_gate_fails_a_finished_merge_with_a_dirty_tree_{name}",
        [*S0(), BEFORE, *MC({"a.js": "from story a\n"}), write(f"{W}/{dirty}", "left behind by the resolver\n"), gate(RESOLVED, REC)],
        ["returned", "returned"],
        [
            *merged_cleanly(0),
            check(ret(1), "keys", value=["detail"]),
            contains(ret(1, "detail"), "not clean"),
            contains(ret(1, "detail"), dirty),
            lacks(ret(1, "detail"), "MERGE_HEAD"),
            *ROG(4),
            *BASE(),
        ],
        seen(),
    )


def other_failure(name: str, token: str, exit_code: int) -> dict:
    """Row 966: any other git failure propagates from the gate."""
    runner = git_runner(answers=(error_answer([token], "forced failure", exit_code),))
    return case(
        "integrate",
        f"any_other_git_failure_propagates_from_the_gate_{name}",
        [*S0(), BEFORE, *MC({"a.js": "from story a\n"}), gate(RESOLVED, runner)],
        ["returned", "raised:GitError"],
        [*merged_cleanly(0), contains(err(1, "attributes", "argv"), token), equals(err(1, "attributes", "exit_code"), exit_code), *BASE()],
        seen(),
    )


INTEGRATE_CASES: list[dict] = [
    *[bad_argument(name, override, needle) for name, override, needle in BAD_ARGUMENTS],
    case(
        "integrate",
        "a_fresh_branch_is_cut_from_the_local_base_when_there_is_no_origin",
        [*S0(), capture("main_sha", R, "rev-parse", "HEAD"), *tip("m5/story-a", {"a.js": "from story a\n"}, "tip"), BEFORE,
         M("m5/story-a"), *parents("p1", "p2")],
        ["returned"],
        [
            equals(ret(0, "created"), True),
            equals(obs("trees", W, "branch"), BRANCH),
            *two_parents(["add b.js", "work on m5/story-a"], "main_sha", "tip"),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "a_fresh_branch_is_cut_from_origin_base_when_origin_resolves",
        [
            *S0(),
            bare(ORIGIN),
            git(R, "remote", "add", "origin", ORIGIN),
            git(R, "push", "origin", "main"),
            *tip("ahead", {"remote-only.txt": "pushed elsewhere\n"}),
            git(R, "push", "origin", "ahead:main"),
            git(R, "branch", "-D", "ahead"),
            git(R, "fetch", "origin"),
            capture("origin_main", R, "rev-parse", "origin/main"),
            capture("head", R, "rev-parse", "HEAD"),
            *tip("m5/story-a", {"a.js": "from story a\n"}, "tip"),
            BEFORE,
            M("m5/story-a"),
            *parents("p1", "p2"),
        ],
        ["returned"],
        [
            check(obs("captured", "origin_main"), "differs_from", other=obs("captured", "head")),
            equals(ret(0, "created"), True),
            *two_parents(["work on ahead", "work on m5/story-a"], "origin_main", "tip"),
            equals(obs("exists", f"{W}/remote-only.txt"), True),
            same_as(obs("repos", R, "branches", "main", 0, "sha"), obs("captured", "main")),
            equals(obs("repos", R, "head"), "main"),
            equals(obs("trees", R, "status"), ""),
            check(obs("repos", R, "refs"), "has_item", where={"name": "refs/remotes/origin/main"},
                  where_same={"sha": obs("captured", "origin_main")}),
            check(obs("repos", ORIGIN, "branches"), "keys", value=["main"]),
            same_as(obs("repos", ORIGIN, "branches", "main", 0, "sha"), obs("captured", "origin_main")),
        ],
        {"trees": [R, W], "repos": [R, ORIGIN], "exists": [f"{W}/remote-only.txt"]},
    ),
    case(
        "integrate",
        "a_clean_merge_reports_what_was_merged",
        [*S0(), capture("main_sha", R, "rev-parse", "HEAD"), *tip("m5/story-a", {"a.js": "from story a\n"}, "tip"), BEFORE,
         M("m5/story-a"), *parents("p1", "p2")],
        ["returned"],
        [
            equals(ret(0), {"created": True, "conflict": False, "files": [], "merged": "m5/story-a", "already_merged": False,
                            "detail": ""}),
            *two_parents(["add b.js", "work on m5/story-a"], "main_sha", "tip"),
            equals(obs("files", f"{W}/a.js"), "from story a\n"),
            equals(obs("trees", W, "merge_head"), None),
            *BASE(),
        ],
        seen(files=[f"{W}/a.js"]),
    ),
    case(
        "integrate",
        "an_existing_branch_and_worktree_are_reused",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-b", {"b.js": "from story b\n"}, "tip_b"),
            BEFORE,
            M("m5/story-a"),
            capture("prior", W, "rev-parse", "HEAD"),
            M("m5/story-b", REC),
            *parents("p1", "p2"),
        ],
        ["returned", "returned"],
        [
            equals(ret(1, "created"), False),
            equals(ret(1, "merged"), "m5/story-b"),
            check(obs("all_git_calls"), "count_containing", value=["worktree", "add"], count=0),
            *two_parents(["Merge branch 'm5/story-a' into m5-integrate", "work on m5/story-b"], "prior", "tip_b"),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "a_removed_worktree_is_re_added_on_the_existing_branch_without_b",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-b", {"b.js": "from story b\n"}, "tip_b"),
            BEFORE,
            M("m5/story-a"),
            capture("prior", W, "rev-parse", "HEAD"),
            git(R, "worktree", "remove", W),
            M("m5/story-b", REC),
            *parents("p1", "p2"),
        ],
        ["returned", "returned"],
        [
            check(obs("all_git_calls"), "count_containing", value=["worktree", "add"], count=1),
            contains(obs("all_git_calls"), ["-C", R, "worktree", "add", W, BRANCH]),
            equals(ret(1, "created"), True),
            equals(ret(1, "merged"), "m5/story-b"),
            *two_parents(["Merge branch 'm5/story-a' into m5-integrate", "work on m5/story-b"], "prior", "tip_b"),
            equals(obs("files", f"{W}/a.js"), "from story a\n"),
            *BASE(),
        ],
        seen(files=[f"{W}/a.js"]),
    ),
    case(
        "integrate",
        "a_tip_given_as_a_commit_sha_is_merged_and_reported_as_given",
        [*S0(), capture("main_sha", R, "rev-parse", "HEAD"), *tip("m5/story-a", {"a.js": "from story a\n"}, "tip"), BEFORE,
         M("<captured:tip>"), *parents("p1", "p2")],
        ["returned"],
        [
            same_as(ret(0, "merged"), obs("captured", "tip")),
            equals(ret(0, "conflict"), False),
            *two_parents(["add b.js", "work on m5/story-a"], "main_sha", "tip"),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "an_already_merged_tip_is_a_stable_no_op",
        [*S0(), *tip("m5/story-a", {"a.js": "from story a\n"}), BEFORE, M("m5/story-a"), capture("head", W, "rev-parse", "HEAD"),
         M("m5/story-a"), M("m5/story-a")],
        ["returned"] * 3,
        [
            equals(ret(0, "already_merged"), False),
            equals(ret(1), no_merge_dict("m5/story-a")),
            equals(ret(2), no_merge_dict("m5/story-a")),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "an_already_merged_tip_never_reaches_git_merge",
        [*S0(), *tip("m5/story-a", {"a.js": "from story a\n"}), BEFORE, M("m5/story-a"), M("m5/story-a", REC)],
        ["returned", "returned"],
        [
            check(obs("all_git_calls"), "count_containing", value=["--is-ancestor"], count=1),
            check(obs("all_git_calls"), "count_containing", value=["merge"], count=0),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "git_saying_already_up_to_date_is_also_the_no_op",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            BEFORE,
            M("m5/story-a"),
            capture("head", W, "rev-parse", "HEAD"),
            M("m5/story-a", git_runner(answers=(error_answer(["--is-ancestor"], "forced: the ancestry probe answers no", 1),))),
        ],
        ["returned", "returned"],
        [
            equals(ret(1, "already_merged"), True),
            equals(ret(1, "merged"), "m5/story-a"),
            equals(ret(1, "conflict"), False),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "a_conflict_is_reported_and_left_in_progress",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-b", {"a.js": "from story b\n"}, "tip_b"),
            BEFORE,
            M("m5/story-a"),
            capture("head", W, "rev-parse", "HEAD"),
            M("m5/story-b", REC),
            capture("merge_head", W, "rev-parse", "MERGE_HEAD"),
        ],
        ["returned", "returned"],
        [
            equals(ret(1, "conflict"), True),
            equals(ret(1, "files"), ["a.js"]),
            equals(ret(1, "merged"), None),
            equals(ret(1, "already_merged"), False),
            equals(ret(1, "created"), False),
            check(ret(1, "detail"), "matches", value=r"(?s).*\S.*"),
            lacks(ret(1, "detail"), "\n"),
            same_as(obs("captured", "merge_head"), obs("captured", "tip_b")),
            contains(obs("files", f"{W}/a.js"), "<<<<<<<"),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            check(obs("all_git_calls"), "count_containing", value=["--abort"], count=0),
            *BASE(),
        ],
        seen(files=[f"{W}/a.js"]),
    ),
    case(
        "integrate",
        "a_conflict_across_several_files_lists_them_all",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "a from a\n", "b.js": "b from a\n"}),
            *tip("m5/story-b", {"a.js": "a from b\n", "b.js": "b from b\n"}),
            BEFORE,
            M("m5/story-a"),
            M("m5/story-b"),
        ],
        ["returned", "returned"],
        [equals(ret(1, "conflict"), True), equals(ret(1, "files"), ["a.js", "b.js"]), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_bad_tip_ref_raises_rather_than_reporting_a_conflict",
        [*S0(), BEFORE, M("m5/no-such-story")],
        ["raised:GitError"],
        [
            check(err(0, "attributes", "exit_code"), "differs", value=None),
            check(err(0, "attributes", "exit_code"), "differs", value=0),
            check(err(0, "attributes", "exit_code"), "differs", value=1),
            equals(obs("trees", W, "merge_head"), None),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "local_edits_the_merge_would_overwrite_raise_and_survive",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-c", {"b.js": "from story c\n"}),
            BEFORE,
            M("m5/story-a"),
            capture("head", W, "rev-parse", "HEAD"),
            write(f"{W}/b.js", "uncommitted edit\n"),
            M("m5/story-c"),
        ],
        ["returned", "raised:GitError"],
        [
            contains(err(1, "attributes", "argv"), "merge"),
            equals(obs("files", f"{W}/b.js"), "uncommitted edit\n"),
            equals(obs("trees", W, "merge_head"), None),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            *BASE(),
        ],
        seen(files=[f"{W}/b.js"]),
    ),
    case(
        "integrate",
        "a_merge_left_in_progress_refuses_the_next_call",
        [
            *S0(),
            *tip("m5/story-c", {"c.txt": "from story c\n"}),
            BEFORE,
            *LC(),
            capture("head", W, "rev-parse", "HEAD"),
            capture("status", W, "status", "--porcelain", raw=True),
            capture("marked", W, "hash-object", "a.js"),
            M("m5/story-c"),
            M("m5/story-b"),
            capture("merge_head", W, "rev-parse", "MERGE_HEAD"),
            capture("status_after", W, "status", "--porcelain", raw=True),
            capture("marked_after", W, "hash-object", "a.js"),
        ],
        ["returned", "returned", "raised:MergeInProgressError", "raised:MergeInProgressError"],
        [
            *left_a_conflict(1),
            *[
                item
                for index in (2, 3)
                for item in (
                    contains(err(index, "message"), "never resolved"),
                    contains(err(index, "message"), "already in progress"),
                    contains(err(index, "message"), W),
                    equals(err(index, "attributes", "worktree"), W),
                )
            ],
            same_as(obs("captured", "merge_head"), obs("captured", "tip_b")),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            same_as(obs("captured", "status_after"), obs("captured", "status")),
            same_as(obs("captured", "marked_after"), obs("captured", "marked")),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "a_differently_spelled_worktree_path_is_still_refused_mid_merge",
        [*S0(), BEFORE, *LC(), M("m5/story-b", worktree=f"{W}/./"), capture("merge_head", W, "rev-parse", "MERGE_HEAD")],
        ["returned", "returned", "raised:MergeInProgressError"],
        [*left_a_conflict(1), same_as(obs("captured", "merge_head"), obs("captured", "tip_b")), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_merge_head_probe_that_fails_otherwise_is_re_raised",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-b", {"b.js": "from story b\n"}),
            BEFORE,
            M("m5/story-a"),
            capture("head", W, "rev-parse", "HEAD"),
            M("m5/story-b", git_runner(answers=(error_answer(["MERGE_HEAD"], "forced: the probe itself broke", 128),))),
        ],
        ["returned", "raised:GitError"],
        [contains(err(1, "attributes", "argv"), "MERGE_HEAD"), same_as(obs("trees", W, "sha"), obs("captured", "head")), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_worktree_not_yet_registered_skips_the_probe",
        [*S0(), *tip("m5/story-a", {"a.js": "from story a\n"}), BEFORE, M("m5/story-a", REC)],
        ["returned"],
        [equals(ret(0, "created"), True), check(obs("all_git_calls"), "count_containing", value=["MERGE_HEAD"], count=0), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_conflict_a_human_resolved_and_committed_is_merged_on_relaunch",
        [
            *S0(),
            BEFORE,
            *LC(),
            write(f"{W}/a.js", "resolved by a human\n"),
            git(W, "add", "a.js"),
            git(W, "commit", "--no-edit"),
            capture("head", W, "rev-parse", "HEAD"),
            M("m5/story-a"),
            M("m5/story-b"),
        ],
        ["returned"] * 4,
        [
            *left_a_conflict(1),
            equals(ret(2), no_merge_dict("m5/story-a")),
            equals(ret(3), no_merge_dict("m5/story-b")),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            equals(obs("trees", W, "merge_head"), None),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "no_forbidden_git_operation_runs_on_any_path",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-b", {"a.js": "from story b\n"}),
            *tip("m5/story-c", {"c.txt": "from story c\n"}),
            BEFORE,
            M("m5/story-a", REC),
            M("m5/story-a", REC),
            M("m5/story-b", REC),
            M("m5/story-c", REC),
        ],
        ["returned", "returned", "returned", "raised:MergeInProgressError"],
        [
            equals(ret(0, "created"), True),
            equals(ret(1, "already_merged"), True),
            equals(ret(2, "conflict"), True),
            *NO_FORBIDDEN(),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "measure_merge_reports_a_merge_left_in_progress",
        [*S0(), BEFORE, *LC(), measure(runner=REC)],
        ["returned", "returned", "returned"],
        [
            *left_a_conflict(1),
            check(ret(2), "keys", value=["marked_files", "merge_in_progress", "status"]),
            equals(ret(2, "merge_in_progress"), True),
            same_as(ret(2, "status"), obs("trees", W, "status")),
            equals(ret(2, "marked_files"), ["a.js"]),
            contains(ret(2, "status"), "a.js"),
            *ROG(4),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "measure_merge_reports_a_finished_merge",
        [*S0(), BEFORE, *MC({"a.js": "from story a\n"}), measure(path(W), REC)],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), {"merge_in_progress": False, "status": "", "marked_files": []}), *ROG(4), *BASE()],
        seen(),
    ),
    *[marked_body(name, body, marked) for name, body, marked in MARKER_BODIES],
    case(
        "integrate",
        "markers_in_a_file_the_merge_did_not_touch_are_ignored",
        [*S0(), commit(R, "legacy.md", MARKED), BEFORE, *MC({"a.js": "from story a\n"}), measure()],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(obs("files", f"{W}/legacy.md"), MARKED), equals(ret(1, "marked_files"), []), *BASE()],
        seen(files=[f"{W}/legacy.md"]),
    ),
    *[unusual_name(name, file_name) for name, file_name in UNUSUAL_NAMES],
    case(
        "integrate",
        "a_touched_binary_file_is_scanned_as_bytes",
        [
            *S0(),
            BEFORE,
            *MC({"a.js": "from story a\n"}),
            write_bytes(f"{W}/blob.bin", b"<<<<<<< \xff\xfe\n\x00\x80\n>>>>>>> \xfe\n".hex().upper()),
            git(W, "add", "blob.bin"),
            git(W, "commit", "-m", "add a binary"),
            measure(),
        ],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), {"merge_in_progress": False, "status": "", "marked_files": ["blob.bin"]}), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_touched_file_that_was_deleted_is_skipped",
        [*S0(), BEFORE, *MC({"a.js": "from story a\n"}), git(W, "rm", "-q", "b.js"), git(W, "commit", "-m", "drop b.js"), measure()],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), {"merge_in_progress": False, "status": "", "marked_files": []}), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_head_with_no_parent_has_nothing_touched",
        [
            mkdir(SOLO),
            git(SOLO, "init", "-q", "-b", "main"),
            git(SOLO, "config", "user.email", "tests@example.com"),
            git(SOLO, "config", "user.name", "agent-manager tests"),
            git(SOLO, "config", "commit.gpgsign", "false"),
            commit(SOLO, "notes.md", MARKED),
            measure(SOLO),
        ],
        ["returned"],
        [equals(ret(0), {"merge_in_progress": False, "status": "", "marked_files": []})],
    ),
    case(
        "integrate",
        "the_gate_passes_a_finished_merge",
        [*S0(), BEFORE, *MC({"a.js": "from story a\n"}), gate(RESOLVED, REC)],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), None), *ROG(4), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "the_gate_fails_a_merge_still_in_progress",
        [
            *S0(),
            BEFORE,
            *LC(),
            capture("head", W, "rev-parse", "HEAD"),
            gate(None, REC),
            capture("merge_head", W, "rev-parse", "MERGE_HEAD"),
        ],
        ["returned", "returned", "returned"],
        [
            *left_a_conflict(1),
            check(ret(2), "keys", value=["detail"]),
            contains(ret(2, "detail"), "MERGE_HEAD"),
            contains(ret(2, "detail"), "commit"),
            contains(ret(2, "detail"), "a.js"),
            same_as(obs("captured", "merge_head"), obs("captured", "tip_b")),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            *ROG(4),
            *BASE(),
        ],
        seen(),
    ),
    *[dirty_tree(name, dirty) for name, dirty in DIRTY_PATHS],
    case(
        "integrate",
        "the_gate_fails_a_committed_resolution_that_kept_the_markers",
        [*S0(), BEFORE, *LC(), git(W, "add", "a.js"), git(W, "commit", "--no-edit"), gate(RESOLVED, REC)],
        ["returned", "returned", "returned"],
        [
            *left_a_conflict(1),
            contains(obs("files", f"{W}/a.js"), "<<<<<<< "),
            check(ret(2), "keys", value=["detail"]),
            contains(ret(2, "detail"), "Conflict markers remain in: a.js"),
            lacks(ret(2, "detail"), "MERGE_HEAD"),
            lacks(ret(2, "detail"), "not clean"),
            *ROG(4),
            *BASE(),
        ],
        seen(files=[f"{W}/a.js"]),
    ),
    case(
        "integrate",
        "the_gate_passes_a_touched_file_with_only_an_underline",
        [*S0(), BEFORE, *MC({"README.md": "Title\n=======\n\nBody.\n"}), gate(RESOLVED, REC)],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), None), *ROG(4), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge",
        [*S0(), BEFORE, *LC(), gate(RESOLVED, REC), gate({"resolved": False})],
        ["returned"] * 4,
        [
            *left_a_conflict(1),
            check(ret(2), "differs", value=None),
            contains(ret(2, "detail"), "MERGE_HEAD"),
            same_as(ret(2), ret(3)),
            *ROG(4),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "the_gate_ignores_markers_in_a_file_the_merge_did_not_touch",
        [*S0(), commit(R, "legacy.md", MARKED), BEFORE, *MC({"a.js": "from story a\n"}), gate(RESOLVED, REC)],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), None), *ROG(4), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "the_gate_names_every_failure_in_order",
        [*S0(), BEFORE, *LC(), write(f"{W}/scratch.txt", "left behind\n"), gate(RESOLVED)],
        ["returned"] * 3,
        [
            *left_a_conflict(1),
            check(ret(2, "detail"), "starts_with", value="The merge is not complete: "),
            check(ret(2, "detail"), "in_order",
                  value=["MERGE_HEAD", "Conflict markers remain in: a.js", "The working tree is not clean: "]),
            check(ret(2, "detail"), "in_order", value=["The working tree is not clean: ", "?? scratch.txt"]),
            check(ret(2, "detail"), "in_order", value=["The working tree is not clean: ", "a.js"]),
            lacks(ret(2, "detail"), "\n"),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "a_merge_head_probe_failing_otherwise_propagates_from_the_gate",
        [
            *S0(),
            BEFORE,
            *MC({"a.js": "from story a\n"}),
            gate(RESOLVED, git_runner(answers=(error_answer(["MERGE_HEAD"], "forced: the probe itself broke", 128),))),
        ],
        ["returned", "raised:GitError"],
        [*merged_cleanly(0), equals(err(1, "attributes", "exit_code"), 128), contains(err(1, "attributes", "argv"), "MERGE_HEAD"), *BASE()],
        seen(),
    ),
    *[other_failure(name, token, exit_code) for name, token, exit_code in OTHER_FAILURES],
    case(
        "integrate",
        "the_gate_raises_for_a_worktree_that_is_not_a_repository",
        [gate(RESOLVED, worktree=f"{CASE}/not-a-repo")],
        ["raised:GitError"],
        [
            check(err(0, "attributes", "exit_code"), "differs", value=None),
            check(err(0, "attributes", "exit_code"), "differs", value=0),
            check(err(0, "attributes", "exit_code"), "differs", value=1),
        ],
    ),
]
"""Every integrate case, in the order of `test_integrate.py`."""
```

- [ ] **Step 2: Run the recording test to see it fail**

Run: `uv run pytest tests/scenario/test_seam_recordings.py tests/scenario/test_seam_recorder.py -q`
Expected: `test_the_steps_recording_passes_its_checks` fails with
`integrate.bad_arguments_raise_before_any_git_invocation_empty_tip: not answered` (the committed recording does not hold the new cases yet); `test_steps_cases_are_well_formed`
passes.

- [ ] **Step 3: Record the steps seam against the pin**

Run: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 2400 uv run python -m tests.scenario.seam_recorder steps`
Expected: `recorded steps -> .../recordings/seams/steps.json`, exit 0; the pin still clean at `74cc2a0`
(`git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing). A failing case is printed as
`steps: <id>: ...`; debug it with the snippet in "How to work through the tasks" (`GROUP = "integrate"`).

- [ ] **Step 4: Run the tests to see them pass**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no skips; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add tests/scenario/steps_cases_integrate.py tests/scenario/recordings/seams/steps.json
git commit -m "test: the integrate step recorded as a seam

recorded: seam steps (334 cases, of which 57 integrate, masked, two identical passes), against am 74cc2a0"
```

### Task 10: The rollup group recorded

**Files:**
- Modify: `tests/scenario/steps_cases_rollup.py` (37 cases)
- Recorded: `tests/scenario/recordings/seams/steps.json`

**Interfaces:**
- Consumes: the builders of `steps_builders` (Task 3), the driver (Task 4).
- Produces: `ROLLUP_CASES`, the rollup cases (`set_status` on the real `brd` board, `stored_status`, `rollup_status`), carrying the pin's `tests/steps/test_rollup.py` in pin line order, first
  `rollup.set_status_really_changes_the_card_on_the_board`. `STEPS_CASES` now holds 371 cases.

- [ ] **Step 1: Write the rollup cases** — replace `tests/scenario/steps_cases_rollup.py` with:

```python
"""The rollup group of the steps seam: `set_status` against a real `brd` board, and the pure status computation."""

from tests.scenario.steps_builders import (
    CASE,
    board,
    call,
    card,
    case,
    contains,
    equals,
    err,
    holding,
    lacks,
    new_card,
    obs,
    one_shot,
    ret,
    status,
)

B = f"{CASE}/b"
"""The case's board folder."""

BOARD = {"board": True}
"""The observation of every card's status."""

DEPTH = 16
"""The pin's `rollup.MAX_ANCESTRY_DEPTH`."""

STATUSES = ("todo", "blocked", "in_progress", "done", "merged", "canceled", "archived")
"""Every status a `rolled_up` entry could carry."""

TERMINALS = ("merged", "canceled", "archived")
"""The terminal statuses `brd` accepts, the pin's parametrize ids of the terminal-card rows."""


def rollup(name: str, do: list[dict], expect: list[str], checks: list[dict], observe: dict | None = None) -> dict:
    """One rollup case."""
    return case("rollup", name, do, expect, checks, observe)


def put(name: str, value: str) -> dict:
    """`set_status(card=<card:name>, status=value, repo_dir=<case>/b)`."""
    return call("set_status", card=card(name), status=value, repo_dir=B)


def entry(name: str, value: str) -> dict:
    """One `rolled_up` entry: the card named `name` and the status written."""
    return {"card": card(name), "status": value}


def result(name: str, value: str, *rolled: dict) -> dict:
    """What `set_status` returns for the card named `name`."""
    return {"card": card(name), "status": value, "rolled_up": list(rolled)}


def shown(name: str, value: str) -> dict:
    """The board shows the card named `name` with `value`."""
    return equals(obs("board", name), value)


def chain() -> list[dict]:
    """The pin's chain of `DEPTH + 2` cards `L0`..`L17`, titled `Level <n>`, each the parent of the next."""
    return [new_card("L0", "Level 0")] + [new_card(f"L{level}", f"Level {level}", f"L{level - 1}") for level in range(1, DEPTH + 2)]


def pure(name: str, function: str, rows: list[tuple[object, object]], parameter: str = "children_statuses") -> dict:
    """A case of pure calls of `function`, one per `(argument, value it returns)` row."""
    return rollup(name, [call(function, **{parameter: argument}) for argument, _ in rows], ["returned"] * len(rows),
                  [equals(ret(index), value) for index, (_, value) in enumerate(rows)])


def terminal_card(terminal: str) -> dict:
    """The pin's 846 row for `terminal`, on the real board."""
    do = [board(B), new_card("M", "m"), new_card("S", "s", "M"), new_card("T", "t", "S"), status("M", "in_progress"),
          status("S", "in_progress"), status("T", terminal), put("T", "done")]
    return rollup(f"set_status_never_overwrites_a_terminal_card_{terminal}", do, ["returned"],
                  [shown("T", terminal), equals(ret(0, "status"), terminal)], BOARD)


def terminal_parent(terminal: str) -> dict:
    """The pin's 855 row for `terminal`, on the real board."""
    do = [board(B), new_card("M", "m"), new_card("S", "s", "M"), new_card("T", "t", "S"), status("M", "in_progress"),
          status("S", terminal), put("T", "done")]
    return rollup(f"rollup_never_overwrites_a_terminal_parent_{terminal}", do, ["returned"],
                  [shown("S", terminal), *[lacks(ret(0, "rolled_up"), entry("S", value)) for value in STATUSES]], BOARD)


MILESTONE_3 = [
    board(B), new_card("M", "Milestone 3"), new_card("S", "Run a milestone", "M"), new_card("T", "Extract the shared driver", "S"),
    new_card("U", "Roll status up the ancestors", "S"),
]
"""The pin's Milestone 3 board: M, its story S, and S's subtasks T and U."""

MILESTONE_4 = [
    board(B), new_card("M", "Milestone 4"), new_card("S", "Serialize the shared resources", "M"),
    new_card("T", "Serialize board writes", "S"),
]
"""The pin's Milestone 4 board: M, its story S, and S's subtask T."""

ROLLUP_CASES: list[dict] = [
    rollup("set_status_really_changes_the_card_on_the_board", [
        board(B), new_card("M", "Milestone 2"), new_card("S", "Close the seams the wiring test found", "M"),
        new_card("T", "Implement the rollup.set_status step", "S"), put("T", "in_progress"),
    ], ["returned"], [
        shown("T", "in_progress"),
        equals(ret(0), result("T", "in_progress", entry("S", "in_progress"), entry("M", "in_progress"))),
        shown("S", "in_progress"), shown("M", "in_progress"),
    ], BOARD),
    rollup("a_second_identical_call_is_a_harmless_no_op", [
        board(B), new_card("T", "Implement the rollup.set_status step"), put("T", "done"), put("T", "done"),
    ], ["returned", "returned"], [
        equals(ret(1), result("T", "done")), equals(ret(0), result("T", "done")), shown("T", "done"),
    ], BOARD),
    rollup("a_later_call_with_a_different_status_overwrites", [
        board(B), new_card("T", "Implement the rollup.set_status step"), put("T", "in_progress"), put("T", "done"),
    ], ["returned", "returned"], [equals(ret(1), result("T", "done")), shown("T", "done")], BOARD),
    rollup("a_nonexistent_card_raises_board_error", [
        board(B), call("set_status", card="deadbeef", status="done", repo_dir=B),
    ], ["raised:BoardError"], []),
    rollup("an_empty_card_id_raises_board_error", [
        board(B), call("set_status", card="", status="done", repo_dir=B),
    ], ["raised:BoardError"], []),
    rollup("the_first_subtask_going_in_progress_starts_story_and_milestone", [*MILESTONE_3, put("T", "in_progress")], ["returned"], [
        equals(ret(0, "rolled_up"), [entry("S", "in_progress"), entry("M", "in_progress")]),
        shown("S", "in_progress"), shown("M", "in_progress"),
    ], BOARD),
    rollup("the_last_subtask_going_done_marks_story_and_milestone_done", [
        *MILESTONE_3, status("T", "done"), status("U", "in_progress"), status("S", "in_progress"), status("M", "in_progress"),
        put("U", "done"), put("U", "done"),
    ], ["returned", "returned"], [
        equals(ret(0), result("U", "done", entry("S", "done"), entry("M", "done"))),
        shown("S", "done"), shown("M", "done"),
        equals(ret(1), result("U", "done")),
    ], BOARD),
    rollup("a_stale_grandparent_is_repaired_past_a_correct_parent", [
        *MILESTONE_3, status("T", "in_progress"), status("S", "in_progress"), put("T", "in_progress"),
    ], ["returned"], [
        equals(ret(0, "rolled_up"), [entry("M", "in_progress")]), shown("S", "in_progress"), shown("M", "in_progress"),
    ], BOARD),
    rollup("a_card_with_no_parent_rolls_nothing_up", [
        board(B), new_card("L", "A card with no parent"), put("L", "in_progress"),
    ], ["returned"], [equals(ret(0), result("L", "in_progress"))]),
    rollup("a_blocked_sibling_counts_as_todo_when_rolling_up", [
        board(B), new_card("S", "Run a milestone"), new_card("T", "Extract the shared driver", "S"),
        new_card("U", "Roll status up the ancestors", "S", blocked_by=("T",)), status("S", "in_progress"), put("T", "todo"),
    ], ["returned"], [
        shown("U", "blocked"), equals(ret(0, "rolled_up"), [entry("S", "todo")]), shown("S", "todo"),
    ], BOARD),
    rollup("a_parent_reported_blocked_is_not_rewritten_to_todo", [
        board(B), new_card("M", "Milestone 3"), new_card("E", "An earlier story", "M"),
        new_card("S", "A story waiting on the earlier one", "M", blocked_by=("E",)),
        new_card("T", "A subtask of the waiting story", "S"), put("T", "todo"),
    ], ["returned"], [shown("S", "blocked"), equals(ret(0, "rolled_up"), [])], BOARD),
    rollup("the_walk_is_capped_at_sixteen_ancestors", [board(B), *chain(), put(f"L{DEPTH}", "in_progress"), put(f"L{DEPTH + 1}", "done")],
           ["returned", "raised:BoardError"], [
        equals(ret(0, "rolled_up"), [entry(f"L{level}", "in_progress") for level in reversed(range(DEPTH))]),
        contains(err(1, "message"), "exceeded maximum ancestry depth"),
        shown(f"L{DEPTH + 1}", "done"),
    ], BOARD),
    rollup("the_whole_rollup_walk_runs_under_the_board_lock", [*MILESTONE_4, put("T", "done")], ["returned"], [
        equals(ret(0, "card"), card("T")),
        equals(obs("locks_free", f"board {B}"), True),
    ], {"locks_free": [{"lock": "board", "path": B}]}),
    rollup("the_card_write_and_whole_walk_are_one_critical_section", [*MILESTONE_4, put("T", "done")], ["returned"], [
        equals(ret(0, "rolled_up"), [entry("S", "done"), entry("M", "done")]),
    ]),
    rollup("a_failed_rollup_releases_the_board_lock", [
        board(B), call("set_status", card="deadbeef", status="done", repo_dir=B), *chain(), put(f"L{DEPTH + 1}", "done"),
    ], ["raised:BoardError", "raised:BoardError"], [
        contains(err(1, "message"), "exceeded maximum ancestry depth"),
        equals(obs("locks_free", f"board {B}"), True),
    ], {"locks_free": [{"lock": "board", "path": B}]}),
    rollup("rollup_reenters_a_board_lock_its_own_thread_already_holds", [
        board(B), new_card("S", "Serialize the shared resources"), new_card("T", "Serialize board writes", "S"),
        holding("board", B, [put("T", "done")], same_thread=True),
    ], ["returned"], [equals(obs("finished", 0), True), equals(ret(0), result("T", "done", entry("S", "done")))]),
    rollup("a_nested_rollup_walk_runs_every_brd_call_under_one_flock", [
        board(B), new_card("M", "Milestone 10"), new_card("S", "Process-wide locks", "M"),
        new_card("T", "Put board writes under the lock", "S"), new_card("U", "A sibling subtask", "S"), put("T", "done"),
    ], ["returned"], [
        equals(ret(0), result("T", "done", entry("S", "in_progress"), entry("M", "in_progress"))),
        equals(obs("locks_free", f"board {B}"), True),
    ], {"locks_free": [{"lock": "board", "path": B}]}),
    pure("stored_status_flattens_blocked_to_todo", "stored_status",
         [("blocked", "todo"), ("todo", "todo"), ("in_progress", "in_progress"), ("done", "done")], parameter="status"),
    pure("rollup_status_is_none_without_children", "rollup_status", [([], None)]),
    pure("rollup_status_is_todo_when_every_child_is_todo", "rollup_status", [(["todo", "todo"], "todo")]),
    pure("rollup_status_counts_blocked_children_as_todo", "rollup_status", [(["todo", "blocked"], "todo"), (["blocked"], "todo")]),
    pure("rollup_status_is_done_when_every_child_is_done", "rollup_status", [(["done", "done"], "done")]),
    pure("rollup_status_is_in_progress_by_progress_not_least_advanced", "rollup_status", [
        (["done", "todo"], "in_progress"), (["done", "blocked"], "in_progress"), (["in_progress"], "in_progress"),
        (["todo", "in_progress", "done"], "in_progress"),
    ]),
    pure("rollup_status_accepts_a_generator", "rollup_status", [(one_shot("done", "done"), "done")]),
    pure("rollup_status_counts_merged_children_as_done", "rollup_status", [
        (["merged", "merged"], "done"), (["merged", "done"], "done"), (["MERGED", "Done"], "done"), (["merged", "todo"], "in_progress"),
    ]),
    *[pure(f"rollup_status_ignores_out_of_play_children_{dead}", "rollup_status", [
        ([dead, "done"], "done"), ([dead, "merged"], "done"), ([dead, "todo"], "todo"), ([dead, "done", "todo"], "in_progress"),
        ([dead, "in_progress"], "in_progress"),
    ]) for dead in ("canceled", "archived", "CANCELED")],
    *[pure(f"rollup_status_writes_nothing_when_every_child_is_out_of_play_{dead}", "rollup_status", [([dead, dead], None)])
      for dead in ("canceled", "archived")],
    *[terminal_card(terminal) for terminal in TERMINALS],
    *[terminal_parent(terminal) for terminal in TERMINALS],
    rollup("rollup_skips_canceled_siblings_and_treats_merged_as_done", [
        board(B), new_card("M", "m"), new_card("S", "s", "M"), new_card("A", "a", "S"), new_card("B", "b", "S"),
        new_card("C", "c", "S"), new_card("D", "d", "S"), status("S", "in_progress"), status("A", "merged"),
        status("B", "canceled"), status("D", "archived"), put("C", "done"),
    ], ["returned"], [
        shown("S", "done"), shown("M", "done"), equals(ret(0, "rolled_up"), [entry("S", "done"), entry("M", "done")]),
    ], BOARD),
]
"""Every rollup case."""
```

- [ ] **Step 2: Run the recording test to see it fail**

Run: `uv run pytest tests/scenario/test_seam_recordings.py tests/scenario/test_seam_recorder.py -q`
Expected: `test_the_steps_recording_passes_its_checks` fails with
`rollup.set_status_really_changes_the_card_on_the_board: not answered` (the committed recording does not hold the new cases yet); `test_steps_cases_are_well_formed`
passes.

- [ ] **Step 3: Record the steps seam against the pin**

Run: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 2400 uv run python -m tests.scenario.seam_recorder steps`
Expected: `recorded steps -> .../recordings/seams/steps.json`, exit 0; the pin still clean at `74cc2a0`
(`git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing). A failing case is printed as
`steps: <id>: ...`; debug it with the snippet in "How to work through the tasks" (`GROUP = "rollup"`).

- [ ] **Step 4: Run the tests to see them pass**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no skips; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add tests/scenario/steps_cases_rollup.py tests/scenario/recordings/seams/steps.json
git commit -m "test: the rollup step recorded as a seam

recorded: seam steps (371 cases, of which 37 rollup, masked, two identical passes), against am 74cc2a0"
```

### Task 11: `NOT_RECORDED.md`, the README, the recordings' tests, and the final record of both seams

**Files:**
- Modify: `tests/scenario/NOT_RECORDED.md` (intro speaks of both seams; 49 entries: 7 launcher, 18 `## steps:`, 24 `## steps, in part:`)
- Modify: `tests/scenario/README.md` (file list, the steps seam, `known: launcher, steps`, the `NOT_RECORDED.md` headings)
- Test: `tests/scenario/test_seam_recordings.py`
- Recorded: `tests/scenario/recordings/seams/steps.json` and `launcher.json` (byte-identical)

**Interfaces:**
- Consumes: `STEPS_CASES` (371 cases), the committed `steps.json`.
- Produces: `test_seam_recordings.STEPS_NOT_RECORDED: list[str]`, `STEPS_IN_PART: dict[str, str]` (pin test name to
  the recorded case id carrying the rest), `_listed(prefix)`.

- [ ] **Step 1: Write the failing tests** (placeholders `<case>/`, `<sha:`, `<stamp>`, `<card:`, `<scratch>`; every
  `## steps: ` and `## steps, in part: ` heading in the literal lists; every in-part case recorded; `_listed(prefix)`)

```bash
git apply <<'EOF_PATCH'
diff --git a/tests/scenario/test_seam_recordings.py b/tests/scenario/test_seam_recordings.py
index 152d11b..ac9e766 100644
--- a/tests/scenario/test_seam_recordings.py
+++ b/tests/scenario/test_seam_recordings.py
@@ -26,6 +26,78 @@ LAUNCHER_NOT_RECORDED = [
 ]
 """Every `## launcher: <name>` heading `NOT_RECORDED.md` may hold: the pin tests the driver cannot reproduce from outside."""
 
+STEPS_NOT_RECORDED = [
+    "test_every_spelling_of_one_repository_shares_one_lock",
+    "test_different_repositories_get_different_locks",
+    "test_concurrent_first_lookups_all_get_the_same_lock",
+    "test_the_repository_lock_is_reentrant",
+    "test_git_lock_is_keyed_by_the_resolved_repository",
+    "test_worktree_add_waits_for_the_git_lock_of_another_process",
+    "test_a_git_lock_timeout_propagates_and_no_worktree_is_added",
+    "test_run_suite_takes_explore_by_name_before_the_keyword_only_runner",
+    "test_the_marker_is_the_exact_literal_validate_writes",
+    "test_an_already_short_lowercase_id_passes_straight_through",
+    "test_a_card_mapping_or_object_resolves_via_its_id_field",
+    "test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins",
+    "test_concurrent_rollups_reach_done",
+    "test_a_rollup_waits_for_another_process_holding_the_board_lock",
+    "test_a_board_lock_timeout_propagates_before_any_brd_call",
+    "test_a_failed_rollup_releases_the_board_flock",
+    "test_the_board_lock_is_one_per_resolved_repository_and_defaults_to_the_cwd",
+    "test_set_status_never_overwrites_a_terminal_card[MERGED]",
+]
+"""Every `## steps: <name>` heading `NOT_RECORDED.md` may hold: the pin tests the steps driver does not record."""
+
+STEPS_IN_PART = {
+    "test_a_missing_git_executable_becomes_a_git_error": "worktree.a_missing_git_executable_becomes_a_git_error",
+    "test_a_different_repository_is_never_blocked_by_this_ones_lock": "worktree.a_different_repository_is_never_blocked_by_this_ones_lock",
+    "test_an_existing_worktree_takes_no_lock": "worktree.an_existing_worktree_takes_no_lock",
+    "test_a_failed_add_releases_the_repository_lock": "worktree.a_failed_add_releases_the_repository_lock",
+    "test_a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock": (
+        "worktree.a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock"
+    ),
+    "test_a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock": (
+        "worktree.a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock"
+    ),
+    "test_a_stale_path_never_forces_a_branch_already_live_at_another_path": (
+        "worktree.a_stale_path_never_forces_a_branch_already_live_at_another_path"
+    ),
+    "test_a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated": (
+        "stale_base.a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated"
+    ),
+    "test_a_stale_branch_is_recreated_on_the_fetched_base": "stale_base.a_stale_branch_is_recreated_on_the_fetched_base",
+    "test_a_command_string_is_split_into_argv_and_never_handed_to_a_shell": (
+        "verify.a_command_string_is_split_into_argv_and_never_handed_to_a_shell"
+    ),
+    "test_a_real_command_that_merely_starts_with_none_letters_still_runs": (
+        "verify.a_real_command_that_merely_starts_with_none_letters_still_runs"
+    ),
+    "test_an_unlaunchable_typecheck_raises_verify_error": "verify.an_unlaunchable_typecheck_raises_verify_error",
+    "test_the_engine_binds_the_real_explore_dump_into_the_run": "verify.the_engine_binds_the_real_explore_dump_into_the_run",
+    "test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase": (
+        "verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase"
+    ),
+    "test_both_ids_reach_every_planned_command_including_explore_extras": (
+        "verify.both_ids_reach_every_planned_command_including_explore_extras"
+    ),
+    "test_a_full_uuid_resolves_through_dag_short_id": "plan_check.a_full_uuid_resolves_through_dag_short_id",
+    "test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing": (
+        "plan_check.an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing"
+    ),
+    "test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run": (
+        "plan_check.neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run"
+    ),
+    "test_a_bad_argument_raises_value_error_before_any_git_runs": (
+        "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides6"
+    ),
+    "test_the_whole_rollup_walk_runs_under_the_board_lock": "rollup.the_whole_rollup_walk_runs_under_the_board_lock",
+    "test_the_card_write_and_whole_walk_are_one_critical_section": "rollup.the_card_write_and_whole_walk_are_one_critical_section",
+    "test_a_failed_rollup_releases_the_board_lock": "rollup.a_failed_rollup_releases_the_board_lock",
+    "test_rollup_reenters_a_board_lock_its_own_thread_already_holds": "rollup.rollup_reenters_a_board_lock_its_own_thread_already_holds",
+    "test_a_nested_rollup_walk_runs_every_brd_call_under_one_flock": "rollup.a_nested_rollup_walk_runs_every_brd_call_under_one_flock",
+}
+"""Every `## steps, in part: <name>` heading `NOT_RECORDED.md` may hold, with the recorded case that carries the rest."""
+
 RAW_VALUES = [
     ("a /tmp/ path", re.compile(r"/tmp/")),
     ("a virtual environment's path", re.compile(r"/\.venv/")),
@@ -74,9 +146,9 @@ def _raw_values(value):
             yield f"{path} is {item!r}, not <duration>"
 
 
-def _listed():
+def _listed(prefix):
     lines = NOT_RECORDED.read_text(encoding="utf-8").splitlines() if NOT_RECORDED.exists() else []
-    return [line.removeprefix("## launcher: ") for line in lines if line.startswith("## launcher: ")]
+    return [line.removeprefix(prefix) for line in lines if line.startswith(prefix)]
 
 
 def test_at_least_one_seam_recording_is_committed():
@@ -118,7 +190,7 @@ def test_the_launcher_recording_shows_its_placeholders():
 
 def test_no_launcher_case_is_both_recorded_and_listed():
     recorded = {case["id"] for case in load(SEAMS_DIR / "launcher.json")["cases"]}
-    listed = _listed()
+    listed = _listed("## launcher: ")
 
     assert [name for name in listed if name in recorded] == []
     assert [name for name in listed if name not in LAUNCHER_NOT_RECORDED] == []
@@ -127,3 +199,20 @@ def test_no_launcher_case_is_both_recorded_and_listed():
 
 def test_the_steps_recording_passes_its_checks():
     assert steps_failures(load(SEAMS_DIR / "steps.json")) == []
+
+
+def test_the_steps_recording_shows_its_placeholders():
+    text = (SEAMS_DIR / "steps.json").read_text(encoding="utf-8")
+
+    assert [placeholder for placeholder in ("<case>/", "<sha:", "<stamp>", "<card:", "<scratch>") if placeholder not in text] == []
+
+
+def test_no_steps_case_is_both_recorded_and_listed():
+    recorded = {case["id"] for case in load(SEAMS_DIR / "steps.json")["cases"]}
+    not_recorded = _listed("## steps: ")
+    in_part = _listed("## steps, in part: ")
+
+    assert [name for name in not_recorded if name in recorded] == []
+    assert sorted(not_recorded) == sorted(STEPS_NOT_RECORDED)
+    assert sorted(in_part) == sorted(STEPS_IN_PART)
+    assert [case_id for case_id in STEPS_IN_PART.values() if case_id not in recorded] == []
EOF_PATCH
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_seam_recordings.py -q`
Expected: `test_no_steps_case_is_both_recorded_and_listed` fails (`sorted(not_recorded) == sorted(STEPS_NOT_RECORDED)`:
the file lists no steps entry yet); the placeholders test passes (Tasks 5-10 recorded every placeholder).

- [ ] **Step 3: Write the entries and the README**

```bash
git apply <<'EOF_PATCH'
diff --git a/tests/scenario/NOT_RECORDED.md b/tests/scenario/NOT_RECORDED.md
index d53414c..e340ee3 100644
--- a/tests/scenario/NOT_RECORDED.md
+++ b/tests/scenario/NOT_RECORDED.md
@@ -1,8 +1,11 @@
 # Not recorded
 
-What cannot be recorded against `am`, one entry each, with the reason. A seam entry's heading is
+What cannot be recorded against `am`, one entry each, with the reason. A launcher entry's heading is
 `## launcher: <pin test>`, naming the test of `am`'s `tests/harness/test_launcher.py` (at `74cc2a0`) that the launcher
-driver cannot reproduce from outside `am`.
+driver cannot reproduce from outside `am`. A steps entry's heading is `## steps: <pin test>` for a test of `am`'s
+`tests/steps/` (at `74cc2a0`, `test_reducers.py` aside) that the steps driver does not record at all, or
+`## steps, in part: <pin test>` for one it records with a part left out or changed; the entry names the pin file, what
+is left out or changed, and the case that records the rest.
 
 ## launcher: test_kill_tree_is_public_and_the_old_name_is_an_alias
 
@@ -33,3 +36,198 @@ Its "never reaches" half needs a monkeypatch. The refusal is recorded by `bwrap_
 ## launcher: test_probe_without_a_runner_uses_the_default_runner
 
 It needs a monkeypatch, and the default runner's answer depends on the host.
+
+## steps: test_every_spelling_of_one_repository_shares_one_lock
+
+Not recorded: `tests/steps/test_worktree.py` compares the identity of the private `worktree._repo_lock` objects for several spellings of one repository, which no public call returns.
+
+## steps: test_different_repositories_get_different_locks
+
+Not recorded: `tests/steps/test_worktree.py` compares the identity of the private `worktree._repo_lock` objects of two folders, which no public call returns.
+
+## steps: test_concurrent_first_lookups_all_get_the_same_lock
+
+Not recorded: `tests/steps/test_worktree.py` checks that eight threads looking up the private `worktree._repo_lock` at once get one and the same object, an identity no public call returns.
+
+## steps: test_the_repository_lock_is_reentrant
+
+Not recorded: `tests/steps/test_worktree.py` acquires the private `worktree._repo_lock` twice in one thread without blocking, which no public call can do.
+
+## steps: test_git_lock_is_keyed_by_the_resolved_repository
+
+Not recorded: `tests/steps/test_worktree.py` compares the identity of `worktree.git_lock` objects, `locks.project_lock`, the lock's `path` and its private `_local`; object identity and private attributes are not plain data the driver can answer.
+
+## steps: test_worktree_add_waits_for_the_git_lock_of_another_process
+
+Not recorded: `tests/steps/test_worktree.py` holds the git lock in another process and observes the wait through the monkeypatched private `locks._backoff`, which the driver never patches.
+
+## steps: test_a_git_lock_timeout_propagates_and_no_worktree_is_added
+
+Not recorded: `tests/steps/test_worktree.py` sets the lock's private `_timeout` to 0 by monkeypatching and holds the lock from another process, which the driver never does.
+
+## steps, in part: test_a_missing_git_executable_becomes_a_git_error
+
+Adapted: `tests/steps/test_worktree.py` monkeypatches `worktree.GIT` to a missing file; the case `worktree.a_missing_git_executable_becomes_a_git_error` instead runs `run_git` with `PATH` set to an empty folder for that call, so git is not found by name.
+
+## steps, in part: test_a_different_repository_is_never_blocked_by_this_ones_lock
+
+Adapted: `tests/steps/test_worktree.py` holds the private `worktree._repo_lock`; the case `worktree.a_different_repository_is_never_blocked_by_this_ones_lock` holds the public `worktree.git_lock` (both its layers) instead.
+
+## steps, in part: test_an_existing_worktree_takes_no_lock
+
+Adapted: `tests/steps/test_worktree.py` holds the private `worktree._repo_lock`; the case `worktree.an_existing_worktree_takes_no_lock` holds the public `worktree.git_lock` (both its layers) instead.
+
+## steps, in part: test_a_failed_add_releases_the_repository_lock
+
+`tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another
+process can take the repository's flock; the case `worktree.a_failed_add_releases_the_repository_lock` checks instead that a fresh thread
+takes and releases the public `worktree.git_lock` of the repository, which holds both layers.
+
+## steps, in part: test_a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock
+
+`tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another
+process can take the repository's flock; the case `worktree.a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock` checks instead that a fresh thread
+takes and releases the public `worktree.git_lock` of the repository, which holds both layers.
+
+## steps, in part: test_a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock
+
+`tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another
+process can take the repository's flock; the case `worktree.a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock` checks instead that a fresh thread
+takes and releases the public `worktree.git_lock` of the repository, which holds both layers.
+
+## steps, in part: test_a_stale_path_never_forces_a_branch_already_live_at_another_path
+
+`tests/steps/test_worktree.py` also checks that the private in-process `worktree._repo_lock` is free and that another
+process can take the repository's flock; the case `worktree.a_stale_path_never_forces_a_branch_already_live_at_another_path` checks instead that a fresh thread
+takes and releases the public `worktree.git_lock` of the repository, which holds both layers.
+
+## steps, in part: test_a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated
+
+`stale_base.a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` records the rest of
+`tests/steps/test_stale_base.py`'s test. It leaves out the last assertion, `reducers.stale_branch_gate(result)["warn"].count(ref) == 1`. The reducer is not a step function and belongs to milestone 1. The `<old tip[:8]>-` prefix is checked as `named_by_sha`, and the trailer is checked against the hash of `plan`, not `result['plan_hash']`.
+
+## steps, in part: test_a_stale_branch_is_recreated_on_the_fetched_base
+
+`stale_base.a_stale_branch_is_recreated_on_the_fetched_base` records both assertions of `tests/steps/test_stale_base.py`'s test.
+The `clone` fixture is built with setup actions. The case is listed `in part` together with 139 because the
+preserved ref it makes feeds `reducers.stale_branch_gate`, which belongs to milestone 1 and is not recorded here.
+
+## steps: test_run_suite_takes_explore_by_name_before_the_keyword_only_runner
+
+`tests/steps/test_verify.py` reads `inspect.signature(verify.run_suite)` (the parameter names, their kinds and
+defaults). That is a fact about the code's shape, not behaviour a call can show, so the steps driver cannot record it.
+
+## steps, in part: test_a_command_string_is_split_into_argv_and_never_handed_to_a_shell
+
+The command string in `tests/steps/test_verify.py` redirects to `/tmp/out`. The recorded case
+`verify.a_command_string_is_split_into_argv_and_never_handed_to_a_shell` uses `/var/out` instead, because a masked
+recording never holds `/tmp/`. The split argv it checks is otherwise the test's.
+
+## steps, in part: test_a_real_command_that_merely_starts_with_none_letters_still_runs
+
+`tests/steps/test_verify.py` monkeypatches `shutil.which`. The recorded case
+`verify.a_real_command_that_merely_starts_with_none_letters_still_runs` instead puts a real executable
+`nonexistent-checker` on a prepended `PATH`, which gives `am` the same input.
+
+## steps, in part: test_an_unlaunchable_typecheck_raises_verify_error
+
+`tests/steps/test_verify.py` monkeypatches `shutil.which`. The recorded case
+`verify.an_unlaunchable_typecheck_raises_verify_error` instead puts a real executable `definitely-not-mypy` on a
+prepended `PATH`, and the scripted runner still raises `FileNotFoundError` for it.
+
+## steps, in part: test_the_engine_binds_the_real_explore_dump_into_the_run
+
+In `tests/steps/test_verify.py`, the binding by `walk.bind_arguments` belongs to the runtime, and the driver cannot
+call it. The recorded case `verify.the_engine_binds_the_real_explore_dump_into_the_run` passes the
+`ExploreResult.model_dump(mode="json")` dump to `run_suite` as a literal `explore` and checks the run.
+
+## steps, in part: test_the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase
+
+In `tests/steps/test_verify.py`, the binding by `walk.bind_arguments` belongs to the runtime. The recorded case
+`verify.the_engine_binds_no_explore_when_the_workflow_has_no_explore_phase` calls `run_suite` with no `explore`
+(what that binding hands over) and checks the exact result.
+
+## steps, in part: test_both_ids_reach_every_planned_command_including_explore_extras
+
+`tests/steps/test_verify.py` monkeypatches `shutil.which`. The recorded case
+`verify.both_ids_reach_every_planned_command_including_explore_extras` instead puts real executables `mypy` and `ruff`
+on a prepended `PATH`, which gives `am` the same input.
+
+## steps: test_the_marker_is_the_exact_literal_validate_writes
+
+`tests/steps/test_plan_check.py` only compares the constant `VALIDATED_MARKER` with a literal and calls nothing, so it has no behaviour for the seam to record.
+
+## steps: test_an_already_short_lowercase_id_passes_straight_through
+
+`tests/steps/test_plan_check.py` calls the private `plan_check._card_short_id`, which the driver does not reach; only public functions are called.
+
+## steps: test_a_card_mapping_or_object_resolves_via_its_id_field
+
+`tests/steps/test_plan_check.py` calls the private `plan_check._card_short_id`, which the driver does not reach; only public functions are called.
+
+## steps: test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins
+
+`tests/steps/test_plan_check.py` calls the private `plan_check._plans_dir`, which the driver does not reach; only public functions are called.
+
+## steps, in part: test_a_full_uuid_resolves_through_dag_short_id
+
+`tests/steps/test_plan_check.py` asserts the private `_card_short_id` of the full uuid, its no-dash form and its uppercase form; the case `plan_check.a_full_uuid_resolves_through_dag_short_id` passes each form to the public `find_validated_plan` instead, with a plan for `a32af745` on disk, and checks that each finds it (the uuid is built at call time with `$join`, so no literal uuid is recorded).
+
+## steps, in part: test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing
+
+`tests/steps/test_plan_check.py` passes each bad id to the private `_card_short_id`; the case `plan_check.an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing` passes each one (and the mapping with no id) to the public `find_validated_plan` instead and expects `ValueError` from each.
+
+## steps, in part: test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run
+
+`tests/steps/test_plan_check.py` calls the private `_plans_dir(None, None)`; the case `plan_check.neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run` calls the public `find_validated_plan("a32af745")` with neither folder instead and checks the `ValueError` names `plans_dir`.
+
+## steps, in part: test_a_bad_argument_raises_value_error_before_any_git_runs
+
+Of `tests/steps/test_docs_commit.py`, the row `overrides6` passes `plan_path="/var/absolute-plan.md"` instead of the
+pin's `/tmp/absolute-plan.md`, since a masked recording never holds a `/tmp/` path; the guard and its needle
+(`needs a worktree-relative plan_path`) are the same. The case `docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides6`
+carries it, the other fourteen rows `..._overrides0` to `..._overrides14` carry the rest unchanged.
+
+## steps: test_concurrent_rollups_reach_done
+
+Not recorded: in `tests/steps/test_rollup.py` this soak test races eight sibling and cousin subtasks, and which thread's call rolls each story and the milestone up depends on scheduling, so the answers differ from pass to pass.
+
+## steps: test_a_rollup_waits_for_another_process_holding_the_board_lock
+
+Not recorded: in `tests/steps/test_rollup.py` it needs a fake `brd` that logs each call, a child process holding the board flock, and the monkeypatched `locks._backoff` to know when the worker is waiting; none of these can be driven through the public functions.
+
+## steps: test_a_board_lock_timeout_propagates_before_any_brd_call
+
+Not recorded: in `tests/steps/test_rollup.py` it monkeypatches the board lock's private `_timeout` and reads a fake `brd`'s call log.
+
+## steps: test_a_failed_rollup_releases_the_board_flock
+
+Not recorded: in `tests/steps/test_rollup.py` it uses a fake `brd` and the private flock probe of `lockhelpers`; the release of the public board lock after a failed rollup is recorded by `rollup.a_failed_rollup_releases_the_board_lock`.
+
+## steps: test_the_board_lock_is_one_per_resolved_repository_and_defaults_to_the_cwd
+
+Not recorded: in `tests/steps/test_rollup.py` it asserts lock-object identity, the private `_local` attribute and the lock path, and changes the working directory; none of it is an answer a public call returns.
+
+## steps: test_set_status_never_overwrites_a_terminal_card[MERGED]
+
+Not recorded: in `tests/steps/test_rollup.py` this row puts the uppercase status `MERGED` on an in-memory board; the real `brd` refuses an uppercase status (`InvalidStatusError`), so the card cannot be set up. The lowercase rows are recorded as `rollup.set_status_never_overwrites_a_terminal_card_<merged/canceled/archived>`.
+
+## steps, in part: test_the_whole_rollup_walk_runs_under_the_board_lock
+
+In `tests/steps/test_rollup.py` the spies on `board.show` and `board.tree` that record whether `board.WRITE_LOCK` is held are monkeypatches and are left out; `rollup.the_whole_rollup_walk_runs_under_the_board_lock` records the result's card and that the public `board.write_lock` of the board folder is free afterwards.
+
+## steps, in part: test_the_card_write_and_whole_walk_are_one_critical_section
+
+In `tests/steps/test_rollup.py` the counting `board.WRITE_LOCK` is a monkeypatch and its acquisition count is left out; `rollup.the_card_write_and_whole_walk_are_one_critical_section` records the `rolled_up` list.
+
+## steps, in part: test_a_failed_rollup_releases_the_board_lock
+
+In `tests/steps/test_rollup.py` the probe of the private in-process `board.WRITE_LOCK` after each failure is replaced by one probe of the public `board.write_lock` of the board folder after both failures; `rollup.a_failed_rollup_releases_the_board_lock` records both `BoardError`s and the depth message.
+
+## steps, in part: test_rollup_reenters_a_board_lock_its_own_thread_already_holds
+
+In `tests/steps/test_rollup.py` the worker holds `board.WRITE_LOCK`; `rollup.rollup_reenters_a_board_lock_its_own_thread_already_holds` holds the public `board.write_lock` of the board folder in the calling thread instead, and records that the call finished and its result.
+
+## steps, in part: test_a_nested_rollup_walk_runs_every_brd_call_under_one_flock
+
+In `tests/steps/test_rollup.py` this runs against a fake `brd`; `rollup.a_nested_rollup_walk_runs_every_brd_call_under_one_flock` builds the same four cards on the real `brd` and records the result and that the board lock is free afterwards, leaving out the fake's call log, its flock probe and the empty-project check.
diff --git a/tests/scenario/README.md b/tests/scenario/README.md
index 4c083ce..340cce0 100644
--- a/tests/scenario/README.md
+++ b/tests/scenario/README.md
@@ -13,6 +13,10 @@ What `am` does on a whole run, recorded so `unlit` can be held to it.
 - `seam_recorder.py`: runs each seam's driver against the pinned `am` and writes its seam recording; the launcher's
   cases (`LAUNCHER_CASES`) and their checks (`launcher_failures`).
 - `seams/launcher_driver.py`: the launcher driver, run with the pin's interpreter.
+- `seams/steps_driver.py`: the steps driver, run with the pin's interpreter.
+- `steps_builders.py`: the builders the steps cases are written with (actions, runners, observations, checks).
+- `steps_cases.py`: the steps seam's cases (`STEPS_CASES`, gathered from `steps_cases_<group>.py`, one module per group)
+  and their checks (`CHECK_OPS`, `steps_failures`).
 - `recordings/seams/`: one seam recording per seam, committed.
 - `NOT_RECORDED.md`: what cannot be recorded, with the reason.
 
@@ -72,14 +76,16 @@ milestone 0 a recording changes only by a pull request that says why.
 
 A seam recording holds what one seam of `am` returns for given inputs, recorded once against the pin so the part of
 `unlit` that rebuilds that seam can be held to it before the whole-run recordings reach it. The first seam is the
-launcher: given a command, a timeout and an isolation mode, what comes back.
+launcher: given a command, a timeout and an isolation mode, what comes back. The second is the steps: given a
+repository, a board or a plan folder built in a known state, what a step's public function returns and what the
+repository, board or folder holds afterwards.
 
 ```
 UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.seam_recorder [SEAM ...]
 ```
 
 The pin, the exit codes and an unknown name behave as for the record command above (an unknown name fails with
-`unknown seam: <name>; known: launcher`). Each seam has a driver under `seams/`, the one kind of file that imports
+`unknown seam: <name>; known: launcher, steps`). Each seam has a driver under `seams/`, the one kind of file that imports
 `agent_manager`: it calls only the seam's public functions, takes plain data and prints plain data, and is never
 imported by a test. The recorder runs it as `uv run --project $UNLIT_PIN_AM python seams/<driver> <request.json>`,
 with private data folders, in a session of its own, twice, each time in a fresh temporary folder. Both answers are
@@ -96,9 +102,19 @@ A seam recording is one JSON object in `recordings/seams/<seam>.json`, its text
 | `cases` | one per case, in the driver's order: `{"id", "call", "given", "returned", "raised", "observed"}`. `given` is the case's input as requested; `raised` is null or `{"type", "message"}`, and `returned` is null when it is not; `observed` is what the driver saw besides the answer (the log, whether a hook ran, whether a process tree is gone) |
 
 In `given` and in what the driver prints, `<python>` stands for the pin's interpreter and `<case>` for the case's own
-folder. The launcher's isolated cases run real `bwrap` and `unshare`, so recording it needs a host where both run; on
-another host those cases fail their checks and nothing is written. The tests read the committed seam recordings
-without `am`.
+folder; in the steps seam, `<card:NAME>` stands for the id of the board card a case made under `NAME`. The launcher's
+isolated cases run real `bwrap` and `unshare`, so recording it needs a host where both run; on another host those
+cases fail their checks and nothing is written. The tests read the committed seam recordings without `am`.
+
+The steps seam's `given` is `{"do": [action, ...], "observe": {...}}`: plain-data actions build a repository, a board
+or a plan folder (`repo`, `git`, `commit`, `write`, `board`, `card`, ...), call actions call a step's public function
+(`call`, `threads`, `holding`), and `observe` names what the driver reads afterwards with plain `git`, the files and
+`brd` (branches, commits, refs, worktrees, files, board statuses). `returned` is one entry per call,
+`{"returned": value}` or `{"raised": {"type", "message", "attributes"}}`; a case whose setup failed has `raised`
+`{"type": "SetupError", ...}` instead. The steps driver needs `git`, `brd` and `uv` on `PATH`. Every driver runs git
+with a private global config (the identity `scenario tests <scenario@example.com>`, no signing), no system config, no
+inherited `GIT_` variable, and the fixed author and committer date `2026-01-01T00:00:00 +0000`, so both passes make
+the same commits.
 
 ## Masking
 
@@ -151,6 +167,7 @@ What fails, and why.
 
 A seam case is listed the same way under `## launcher: <test>`, naming the test of `am`'s
 `tests/harness/test_launcher.py` that the launcher driver cannot reproduce from outside `am`, or the case that could
-not be made to pass.
+not be made to pass. The steps seam's entries are `## steps: <test>` for a test of `am`'s `tests/steps/` that is not
+recorded at all, and `## steps, in part: <test>` for one recorded with a part left out or changed, saying what.
 
 The file exists only when it has an entry.
EOF_PATCH
```

- [ ] **Step 4: Record both seams again**

Run: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 2400 uv run python -m tests.scenario.seam_recorder`
Expected: `recorded launcher -> ...` and `recorded steps -> ...`, exit 0. Then:

```bash
git diff --exit-code tests/scenario/recordings/seams/launcher.json && echo launcher unchanged
git -C /home/mtts/Code/agent-manager-pin status --porcelain
git -C /home/mtts/Code/agent-manager-pin rev-parse --short HEAD
```

Expected: `launcher unchanged`; nothing; `74cc2a0`. (`steps.json` comes out identical to Task 10's, since nothing it
records changed; `git status` may show it unchanged.)

- [ ] **Step 5: Run every gate**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no skips (the planner saw `432 passed` for `tests/scenario` and `3354 passed` for the gate);
`All checks passed!`; `OK: no violations` with the same `enforcement` lines as before this card. Then
`git diff --name-only 594a5c3 | xarch review --files-from - --pieces --format json` if its key is set (advisory; skip on
exit 2).

- [ ] **Step 6: Commit**

```bash
git add tests/scenario/NOT_RECORDED.md tests/scenario/README.md tests/scenario/test_seam_recordings.py tests/scenario/recordings/seams/
git commit -m "test: list what the steps seam does not record, and document the steps seam

recorded: seam steps (371 cases, masked, two identical passes), against am 74cc2a0
recorded again: seam launcher, unchanged
NOT_RECORDED.md: 18 steps entries (worktree 589 602 611 834 846 857 915; verify 547; plan_check 18 74 86 110;
rollup 434 644 696 710 718 and the MERGED row of 846) and 24 in-part entries (worktree 146 747 771 794 813 1127 1186;
stale_base 139 184; verify 508 702 847 867 895 1243; plan_check 78 94 116; docs_commit 454; rollup 305 367 389 404 669)
masks: stale-stamp and docs-scratch added; no case removed"
```

---

## Self-review against the spec

**Coverage.** B1 (driver: request shape, tokens, argument objects, output substitutions, raised attributes, every
setup and call action, git/command/read runners, every observation) — Task 4. B2 (`SEAMS["steps"]`, `STEPS_TIMEOUT`,
`run_driver` names its seam, git isolation and fixed dates) — Tasks 2 and 4. B3 (`STEP_GROUPS`, `STEP_FUNCTIONS`,
`ACTION_KINDS`, `CHECK_OPS`, `steps_failures` and its messages) — Task 3. B4 (every row of every table) — Tasks 4-10:
worktree 48, stale_base 9, verify 119, plan_check 41, docs_commit 60, integrate 57, rollup 37 = 371 cases, none
removed. B5 (`stale-stamp`, and `docs-scratch` per its last paragraph) — Task 1. B6 (setup failures and failed checks
write nothing) — Task 3's rows and the record command. B7 — Task 11 (with the four extra in-part entries, departure
6). B8 — Tasks 1 and 11. The spec's Tests section: `test_seam_recorder.py` rows — Tasks 2-4; `test_masking.py` —
Task 1; `test_seam_recordings.py` — Tasks 4 and 11. Verification before finishing — Task 11 Steps 4-6.

**Placeholders.** None: every code step is a patch cut from a tested copy or a whole file's content; every command
has its expected output.

**Consistency.** Names used across tasks were checked by running the end state: `run_driver(name, ...)`,
`Seam(..., timeout=...)`, `SEAM_GIT_DATE`, `STEPS_TIMEOUT`, `action_kind`, `calls_of`, `passes`, `case_failures`,
`steps_failures`, `<GROUP>_CASES`, the builders' names. At the end state, `env -u UNLIT_PIN_AM uv run pytest
tests/scenario -q` gave 432 passed, `uv run pytest -q` 3354 passed, `uv run ruff check` and `uv run xarch check
--strict` clean with no new enforcement entry, and the record command (both seams) exited 0 in about 4.5 minutes with
`launcher.json` byte-identical and the pin clean.

**Review Focus.** Each of its five lines has its test in the owning task (Tasks 1, 2, 3, 11).
