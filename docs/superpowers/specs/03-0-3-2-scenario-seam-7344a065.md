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
