# 06.1.3 workflow: the check service and the protected paths

Card `851865d0`, the third subtask of story S1 ("The loop in the workflow", card `4dbd9e76`) of milestone M06, the
checker loop. The parent design is `docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` and its plan is
`docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`; both are read from the local branch `m06-spec`
(`git show m06-spec:<path>`). Citations below are "design §n, l. a-b" and "plan l. a-b", line numbers of those files at
`m06-spec`.

This card adds the service a check step will run (`CheckService.run`), the two gates of the fixer
(`protected_untouched_gate`, `fix_committed_gate`), the pure protected-path rules, and `CheckError`. **Nothing calls
any of it yet**: card 06.1.5 declares the steps that do. No workflow, digest, event, binding, run row or existing test
changes.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| A checker prints one JSON object on stdout whose `findings` is a list; reading it is `read_findings` (card 06.1.1) | design §3, l. 53-69 |
| One command's run: exit 0 + no finding is clean; any exit + at least one finding is findings; non-zero + no finding is broken `<command> exited <code> but reported no finding`; not a document is broken `<command> printed no findings document (one JSON object with a "findings" list): <reason>`; cannot start is broken `could not run <command>: <error>` | design §3, l. 71-79 |
| A command killed at its timeout is read by the same rows; broken raises `CheckError` and is never clean; a silent checker must still print `{"findings": []}` | design §3, l. 81-83 |
| All commands run, in order, even after one reports findings; the first broken one stops the step | design §3, l. 85-86 |
| The report: exactly `clean`, `count`, `findings`, `detail`, `protected`, in that order; rows in command order then document order, each `{"command", "message", "file", "line", "rule", "fix", "hint"}`; the brief; the `All of them:` line only with an attempt folder | design §3.1, l. 88-111 (built by `check_report`, card 06.1.1) |
| With an attempt folder the step writes the whole report's `findings` as `findings.json` there and appends each command's output to the suite logs as `verify` does | design §3.1, l. 111-112 |
| `CheckService(runner: CommandRunner, logs: SuiteLogs, files: Files, git: GitPort)` in `workflow/application/services/check_service.py` | design §5.1, l. 141-142 |
| `run(checks, worktree, protected=(), *, log_dir=None, run_id=None, card=None) -> dict[str, object]`: plans as `verify` does, runs in `worktree` with the id overlay; `ValueError` for a bad worktree or a malformed command before anything runs; `CheckError` for a broken checker | design §5.1, l. 144-147 |
| The protected-path rules are pure and go to `application/logic/protected_paths.py` | design §5.1, l. 150-152 |
| `CheckError` in `workflow/domain/errors.py`, shaped like `VerifyError` | design §5.1, l. 155 |
| An entry protects the file of that name or everything under the folder of that name; a trailing `/` changes nothing; no patterns; `unlit.toml` is always protected | design §6.1, l. 217-219; §12 q. 11, l. 391 |
| The fingerprint: `{<path relative to the worktree>: <sha256 of the bytes>}` for every regular file at or under an entry, read through `Files`; a missing entry gives no key; a folder that resolves outside the worktree is not entered; `run` puts it in its report | design §6.2, l. 225-228 |
| `protected_untouched_gate(check, worktree, protected)`: any path added, removed or changed gives `{"blocked": "protected", "detail": "the fixer changed protected path(s): <paths, sorted, joined by ", ">. Nothing it did is accepted; put those paths back as they were, then resume."}`; a `check` with no fingerprint is blocked too | design §6.3, l. 232-236 |
| `fix_committed_gate(worktree)`: `git status --porcelain --untracked-files=all`; not clean gives `{"blocked": "fix", "detail": "the fix is not committed, so the branch would not hold it: <lines>"}` | design §6.3, l. 237-238 |
| Neither gate reads the fixer's result | design §6.3, l. 240 |
| No checker, no difference; the engine names no checker; nothing under `tests/scenario/`; no `#` comments; docstrings state the contract only | design §1, l. 27-31; §9, l. 318-333; card; `CLAUDE.md` |
| The files and the test names | plan l. 86-110; design §10, l. 339, 342 |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` stay green | card; `CLAUDE.md` |

Where the card and the design differ: they agree. Where the design and the code differ: they agree. The design leaves
these open, and this spec settles each (all conservative, none observable by any run today):

1. The worktree refusal texts of `run` and `protected_untouched_gate` (section 4.1).
2. `run` with no command left after planning (an empty list, or only blank or none-like entries) is refused with
   `ValueError`, not answered as clean: a check that runs nothing is the "misconfigured checker that always passes"
   design §3, l. 82-83 exists to stop. `CheckConfig` already requires one command (design §7.2, l. 272), so no caller
   meets this.
3. `protected_entries` refuses an entry that is not a non-blank relative path without a `..` part. The profile refuses
   the same (design §7.1, l. 263); refusing it here too keeps an absolute entry such as `/etc` from making the service
   read outside the worktree.
4. The fingerprint is taken after the last command ran, so a broken checker raises before any protected file is read;
   its keys are sorted.
5. A symlinked folder that resolves to a folder already on the current walk is not entered again (a cycle guard).
6. The `<lines>` of `fix_committed_gate` are `dirty_paths(status)` joined by `"; "`, as `merge_verdict` joins them.
7. The text for a `check` with no fingerprint (section 5.1).
8. `findings.json` holds `json.dumps(<findings>, indent=2) + "\n"` with `ensure_ascii` left `True`.

## 2. Files

`uv run xarch where` was run on each new path; the placements below are its answers.

| File | Kind | Change |
|---|---|---|
| `unlit/modules/workflow/domain/errors.py` | domain | add `CheckError` |
| `unlit/modules/workflow/application/logic/protected_paths.py` | logic, new | `PROFILE_FILE`, `protected_entries`, `changed_paths` |
| `unlit/modules/workflow/application/services/check_service.py` | service, new | `CheckService` |
| `tests/fakes/fake_files.py` | fake | optional `links` (section 6) |
| `tests/modules/workflow/application/ports/test_files.py` | integration (existing) | the fake's new behaviour |
| `tests/modules/workflow/domain/test_errors.py` | unit (existing) | `CheckError`'s shape |
| `tests/modules/workflow/application/logic/test_protected_paths.py` | unit, new | section 3 |
| `tests/modules/workflow/application/services/test_check_service.py` | integration, new | sections 4 and 5 |

No file under `unlit/bootstrap/`, `tests/scenario/`, a workflow declaration or a controller changes. `xarch` is
written nowhere under `unlit/`.

## 3. `protected_paths.py` (pure)

- `PROFILE_FILE = "unlit.toml"`.
- `protected_entries(protected: object) -> list[str]`:
  - `PROFILE_FILE` first, then each entry of `protected` in its order, each with every trailing `/` removed, each
    once (an entry equal to an earlier one after the removal is dropped; `unlit.toml` and `unlit.toml/` listed again
    are dropped).
  - `protected` that is a `str`, `bytes`, `bytearray` or not iterable raises
    `ValueError("the protected paths need a list of relative paths, got <protected!r>")`.
  - The first entry that is not a `str`, is blank after the removal, is absolute (`PurePosixPath(entry).is_absolute()`)
    or has a `..` part raises
    `ValueError("a protected path must be a relative path inside the repository, got <entry!r>")`, `<entry!r>` being the
    entry as given, before the removal (`"/"` is named `'/'`).
  - Idempotent: `protected_entries(protected_entries(x)) == protected_entries(x)`; `protected_entries(())` is
    `["unlit.toml"]`.
- `changed_paths(before: Mapping[str, str], after: Mapping[str, str]) -> list[str]`: every key in either mapping whose
  value differs between them (present in one only counts as differing), sorted, each once. Equal mappings give `[]`.

## 4. `CheckService.run`

`run(checks, worktree, protected=(), *, log_dir=None, run_id=None, card=None) -> dict[str, object]`. The parameter
names and kinds are exactly these (the step runner binds by name: `_judge` in `services/step_runner.py` supplies
`log_dir` and `run_id` only to a step that declares them).

### 4.1 Refusals, before anything runs

In this order, each a `ValueError`, with no runner call, no log started, no file read:

1. `worktree` not a `str` or `PurePath`: `check.run needs an absolute worktree path, got <worktree!r>`.
2. `worktree` blank once stripped, not absolute, or not a folder by `runner.is_directory`:
   `check.run needs an existing absolute worktree directory, got <worktree!r>`.
3. `checks` malformed: `plan_commands`' own `ValueError`, text unchanged (it starts `verify.run_suite`; card 06.1.1's
   and `verify`'s texts are not touched).
4. No command left after planning: `check.run needs at least one checker command, got <checks!r>`.
5. `run_id` or `card` malformed: `id_overlay`'s own `ValueError`.
6. `protected` malformed: `protected_entries`' `ValueError` (section 3).

### 4.2 Running

- With `log_dir`, `logs.start(log_dir)` before the first command (its `OSError` propagates).
- Each planned command, in order: `shown = display(command, argv)`; `runner.run(argv, <stripped worktree>, overlay or
  None)` where `overlay = id_overlay(run_id, card)`; a `FileNotFoundError`, `PermissionError` or `NotADirectoryError`
  raises `CheckError(f"could not run {shown}: {error}", argv=argv)` from it. With `log_dir`, its stdout section and
  stderr section are appended (`log_section(shown, exit_code, text)`) **before** it is judged, so a broken command's
  output is in the logs.
- Judging one command's result (design §3 table):
  - `read_findings(stdout)` raises `ValueError(reason)`: raise `CheckError(f'{shown} printed no findings document (one
    JSON object with a "findings" list): {reason}', argv=argv)`, whatever the exit code.
  - no finding and `exit_code != 0` (a timeout's `-9` included): raise `CheckError(f"{shown} exited {exit_code} but
    reported no finding", argv=argv)`.
  - otherwise its rows `finding_rows(shown, findings)` are added; the next command runs.
- The first broken command stops the step: no later command runs, no fingerprint is taken, no `findings.json` is
  written; the log sections already appended stay.

### 4.3 The answer

After the last command: the fingerprint (section 4.4) of `protected_entries(protected)`; then
`report = check_report(rows, fingerprint, str(log_dir) if log_dir is not None else None)`; with `log_dir`,
`files.append_text(log_dir / "findings.json", json.dumps(report["findings"], indent=2) + "\n")` (written also when
clean, as `[]`); then `report` is answered. An `OSError` of that write propagates.

### 4.4 The fingerprint

Over `Files` only (the service calls no `Path.resolve`, `open` or `os`):

- `root = files.real_path(Path(worktree))`.
- For each entry: `path = Path(worktree) / entry`.
  - `files.is_file(path)`: key `PurePosixPath(entry).as_posix()` (so `./a` and `a//b` key as `a` and `a/b`, as a walk
    would), value
    `hashlib.sha256(files.read_bytes(path)).hexdigest()`.
  - `files.is_folder(path)`: walked (below).
  - neither: no key.
- Only folders are held inside the worktree: a regular file reached at or under an entry is hashed even when it is a
  symlink to a file outside (design §6.2 limits folders only).
- A folder (an entry itself included) is walked only when `files.real_path(folder)` is `root` or under it, and is not the real path of a folder
  already on the current walk. Its names come from `files.list_names(folder)`, sorted; each child that `is_file` gives a
  key (its path relative to `Path(worktree)`, through the names walked, as posix text) and each that `is_folder` is
  walked by the same rule. Anything else is skipped.
- Overlapping entries give each file once. The answer is a `dict` with its keys sorted.
- An `OSError` of `list_names` or `read_bytes` propagates.

## 5. The two gates

### 5.1 `protected_untouched_gate(check, worktree, protected) -> dict[str, str] | None`

- `check` not a `Mapping`, or `check.get("protected")` not a `Mapping`:
  `{"blocked": "protected", "detail": "the check holds no fingerprint of the protected paths, so nothing the fixer did is accepted."}`.
  No file is read. An empty mapping `{}` **is** a fingerprint.
- Otherwise `worktree` and `protected` are refused as in section 4.1 (steps 1, 2 and 6, same texts with `check.run`
  replaced by `check.protected_untouched_gate`), then the fingerprint of section 4.4 is taken and
  `changed = changed_paths(check["protected"], now)`.
- `changed` empty: `None`. Else `{"blocked": "protected", "detail": "the fixer changed protected path(s): " +
  ", ".join(changed) + ". Nothing it did is accepted; put those paths back as they were, then resume."}`.

### 5.2 `fix_committed_gate(worktree) -> dict[str, str] | None`

- One git call: `git.run(["-C", str(worktree), "status", "--porcelain", "--untracked-files=all"])`.
- `lines = dirty_paths(status)` (from `application/logic/merge_gate.py`); empty: `None`. Else
  `{"blocked": "fix", "detail": "the fix is not committed, so the branch would not hold it: " + "; ".join(lines)}`.
- A `GitError` propagates: never a pass, never a verdict.

Neither gate has a parameter named `result`, so neither reads the fixer's result (the gate binder binds by name).

## 6. The fake: `FakeFiles(links=...)`

`FakeFiles` has no symlinks today, so "a folder that resolves outside the worktree is not entered" cannot be shown over
it. It gains a last, keyword-or-positional argument `links: Mapping[Path, Path] | None = None`: each key is a link, its
value the link's target.

- A link's name is listed by `list_names` of its parent folder.
- `real_path(path)`: `os.path.normpath(path)` with the longest link that is `path` or one of its parents replaced by its
  target, repeated until no link applies or 40 times.
- When `links` is not empty, `is_folder`, `is_file`, `list_names` and `read_bytes` answer for that resolved path;
  `asked`, `listed`, `read`, `refused` and the errors' paths keep the path as given. `read_text`, `append_text` and
  `same_place` do not follow links.
- With no `links`, nothing is resolved that is not today (`list_names` and `read_bytes` do not start to
  `normpath`): every answer and every record in `asked`, `listed` and `read` is what it is today; the class
  docstring says the new behaviour.

## 7. `CheckError`

`CheckError(message: str, *, argv: list[str])`, a `RuntimeError`: `.message` as given, `.argv` a copy (a later change
to the caller's list does not reach it), `str(error) == f"{message} (argv={argv!r})"`. Docstring: a checker command
that could not be run or did not print a findings document.

## 8. Tests

Every test is written before its code and fails first for the missing name or the wrong verdict. No test reaches a
private name, asserts on the wall clock, is skipped or marked xfail; no `#` comments.

### 8.1 Unit: `tests/modules/workflow/application/logic/test_protected_paths.py`

Unit tier (`xarch where`: pure logic, imports `application/logic/` only).

- `test_the_profile_file_is_always_first_and_listed_once`: `()` → `["unlit.toml"]`; `("a", "unlit.toml")` →
  `["unlit.toml", "a"]`.
- `test_a_trailing_slash_changes_nothing_and_duplicates_are_dropped`: `("architecture/", "architecture", "b//")` →
  `["unlit.toml", "architecture", "b"]`.
- `test_entries_keep_their_order`.
- `test_protected_entries_is_idempotent`.
- `test_a_string_or_non_iterable_is_refused` (parametrized `"a"`, `b"a"`, `3`), with the pinned text.
- `test_an_entry_that_is_not_a_relative_path_inside_is_refused` (parametrized `3`, `""`, `"/"`, `"/etc"`, `"../x"`,
  `"a/../b"`), with the pinned text naming the entry.
- `test_changed_paths_names_changed_added_and_removed_sorted`: before `{"b": "1", "c": "2", "a": "3"}`, after
  `{"b": "9", "a": "3", "d": "4"}` → `["b", "c", "d"]`.
- `test_equal_fingerprints_have_no_changed_path`, including `{}` and `{}`.

### 8.2 Unit: `CheckError`

In `tests/modules/workflow/domain/test_errors.py`, where `VerifyError` is tested: `test_check_error_keeps_message_and_a_copy_of_argv`
(message, argv copy, `str`). Unit tier, a domain record.

### 8.3 Integration: `tests/modules/workflow/application/services/test_check_service.py`

Integration tier (`xarch where`: a service over the fakes `FakeCommandRunner`, `FakeSuiteLogs`, `FakeFiles`,
`FakeGitPort`). The names the plan gives (plan l. 99-110; the first and the last two are added by this spec), and what each pins:

- `test_run_takes_the_keyword_only_options_after_protected`: the signature's names, kinds and defaults.
- `test_a_clean_check_reports_clean_and_the_fingerprint`: one command printing `{"findings": []}`, exit 0; the report is
  exactly `{"clean": True, "count": 0, "findings": [], "detail": "", "protected": {"unlit.toml": <sha256>}}` with keys
  in that order; a worktree with no `unlit.toml` gives `"protected": {}`.
- `test_findings_of_every_command_are_reported_in_order`: two commands, the first exit 0 with one finding, the second
  exit 1 with two; both ran; three rows in command then document order, each row's `command` the shown text; `count` 3;
  the brief without an `All of them:` line.
- `test_a_broken_checker_raises`, parametrized one case per broken row, each asserting `CheckError`'s `message` exactly,
  its `argv`, and that **no later command ran**: not JSON on exit 0; `{"other": []}` on exit 1; non-zero with
  `{"findings": []}`; a timed-out result (`exit -9`, empty stdout) reads as not a document; a runner raising
  `FileNotFoundError` gives `could not run <shown>: <error>`. One extra case: a first command with findings then a
  broken second raises (findings never mask a broken checker).
- `test_a_malformed_command_or_worktree_is_refused_before_anything_runs`, parametrized over the six refusals of
  section 4.1 with their texts; each asserts `runner.calls == []`, `logs.asked == []`, `files.read == []`.
- `test_a_check_with_an_attempt_folder_writes_its_logs_and_findings`: both logs started then each command's sections
  appended; `findings.json` equals `json.dumps(report["findings"], indent=2) + "\n"`; the brief's last line is
  `All of them: <log_dir>/findings.json`; a clean check writes `[]\n`; a broken command keeps its own log section and
  writes no `findings.json`.
- `test_each_command_gets_the_run_and_card_ids`: env overlay `{"UNLIT_RUN_ID": ..., "UNLIT_CARD_ID": ...}`; with no ids
  the env is `None`; cwd is the stripped worktree.
- `test_the_fingerprint_covers_files_and_folders_and_stays_inside_the_worktree`: entries `("architecture/", "missing",
  "pyproject.toml")` over `FakeFiles(links=...)`: nested files keyed by relative posix path with their sha256; the
  missing entry gives no key; a link inside `architecture` to a folder outside the worktree is not entered; a link back
  to `architecture` itself is not walked twice; an entry that is itself a link to a folder outside gives no key; the keys are
  sorted; overlapping entries (`"architecture"`, `"architecture/sub"`) give each file once.
- `test_a_changed_added_or_removed_protected_path_fails_the_fix`: fingerprint from `run`, then the fake's files changed
  (one edited, one added, one removed, `unlit.toml` edited); the gate answers the pinned dict with the four paths
  sorted and joined by `", "`.
- `test_untouched_protected_paths_pass`: `None`; also with `check["protected"] == {}` and nothing protected on disk.
- `test_a_check_without_a_fingerprint_fails_the_fix`, parametrized `None`, `"text"`, `{}` (no key),
  `{"protected": None}`, `{"protected": ["a"]}`: the pinned no-fingerprint dict, no file read.
- `test_a_dirty_tree_fails_the_fix_and_a_clean_one_passes`: status `""` → `None`; status with an untracked file and a
  staged-only change → the pinned dict with `dirty_paths` lines joined by `"; "`; the git argv exactly as section 5.2.
- `test_a_git_error_in_the_commit_gate_propagates`: a scripted `GitError` is raised, that very object.
- `test_neither_gate_takes_the_fixers_result`: no parameter named `result` in either signature.

### 8.4 Integration: `tests/modules/workflow/application/ports/test_files.py`

- `test_fake_files_follows_links_when_given_them`: `real_path`, `is_folder`, `is_file`, `list_names` and `read_bytes`
  through a link, a link listed in its parent, a link to a link.
- The existing tests of `FakeFiles` stay unchanged and green (no-link behaviour).

## 9. Review focus for the planner

1. A symlink cycle inside a protected folder: the walk must end (section 4.4 cycle guard), tested.
2. An absolute or `..` protected entry reaching outside the worktree: refused (section 3), tested.
3. Exit 0 with findings is findings, not clean; findings then a broken command still raises: tested.
4. A clean check with an attempt folder still writes `findings.json` (`[]`), so the brief's pointer never names a missing
   file: tested.
5. A finding message holding non-ASCII or a lone surrogate must not make the `findings.json` write raise
   (`ensure_ascii=True`): add a case to the attempt-folder test.

## 10. Out of scope

- The fixer role, `FixResult`, the prompt inputs (card 06.1.4); `check_is_clean` and `no_findings_gate` (they exist, in
  `application/logic/check_gates.py`, from card 06.1.1); the checked `task` and `repair` workflows and any declared step that calls
  this service (06.1.5); a walk's `checks` and binding (06.1.6); the profile's `[check]` table and anything in `runs`
  (S2, S3); `bootstrap/` wiring (06.3.x); `docs/project/engine-deviations.md` (06.3.4).
- Any change to `xarch`, a `[check]` table in this repository's `unlit.toml`, a `--check` flag, patterns in
  `check.protected`, a checker that only warns (design §12-13).

---

# 06.1.3 The Check Service And The Protected Paths Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `CheckError`, the pure protected-path rules (`protected_entries`, `changed_paths`), a `FakeFiles` that can
hold symlinks, and `CheckService` with `run`, `protected_untouched_gate` and `fix_committed_gate`, none of it called by
any workflow yet.

**Architecture:** `CheckError` is a domain error shaped like `VerifyError`. The protected-path rules are pure functions in
`application/logic/protected_paths.py`. `CheckService` (in `application/services/check_service.py`) plans and runs the
checker commands as `VerifyService.run_suite` does, judges each command's output with `read_findings`, builds its answer
with `check_report` (both from card 06.1.1, `application/logic/findings.py`), fingerprints the protected paths through
the `Files` port only, and offers the two fixer gates. `FakeFiles` gains optional `links` so the "stays inside the
worktree" and cycle rules can be shown without a disk.

**Tech Stack:** Python 3.13, `hashlib`, `json`, `pathlib`, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/06-1-3-workflow-the-851865d0.md` (prepended above, in full).

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green at the end of every task.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted).
- Docstrings state the contract only: no history, no implementation, no comparison with `am`.
- Nothing under `unlit/bootstrap/`, `tests/scenario/`, a workflow declaration or a controller changes. No `xarch` named
  anywhere under `unlit/`. No existing test is edited; existing `FakeFiles` behaviour with no `links` is unchanged.
- Never loosen the profile, a guard, a gate or an existing test.
- Line length 140 (`ruff.toml`).
- Exact texts (copied from the spec):
  - `check.run needs an absolute worktree path, got <worktree!r>`
  - `check.run needs an existing absolute worktree directory, got <worktree!r>`
  - `check.run needs at least one checker command, got <checks!r>`
  - the same two worktree texts with `check.run` replaced by `check.protected_untouched_gate`
  - `the protected paths need a list of relative paths, got <protected!r>`
  - `a protected path must be a relative path inside the repository, got <entry!r>`
  - `could not run <shown>: <error>`
  - `<shown> printed no findings document (one JSON object with a "findings" list): <reason>`
  - `<shown> exited <code> but reported no finding`
  - `{"blocked": "protected", "detail": "the check holds no fingerprint of the protected paths, so nothing the fixer did is accepted."}`
  - `{"blocked": "protected", "detail": "the fixer changed protected path(s): <paths, sorted, joined by ", ">. Nothing it did is accepted; put those paths back as they were, then resume."}`
  - `{"blocked": "fix", "detail": "the fix is not committed, so the branch would not hold it: <dirty_paths joined by "; ">"}`
- `findings.json` holds `json.dumps(report["findings"], indent=2) + "\n"`, `ensure_ascii` left `True`.
- `PROFILE_FILE = "unlit.toml"`, always protected, always first.
- Stop a stuck test with `timeout 600 uv run pytest ...`; never `pkill`/`killall`.

## Review Focus

1. A symlink cycle inside a protected folder (a link back to the folder it sits in): the walk ends and keys each file
   once. Pinned in Task 4, `test_the_fingerprint_covers_files_and_folders_and_stays_inside_the_worktree` (the `loop` link),
   which would hang on the fake without the guard.
2. An absolute or `..` protected entry (`/etc`, `../x`, `a/../b`, `/`): refused before any file is read. Pinned in Task 2,
   `test_an_entry_that_is_not_a_relative_path_inside_is_refused`, and in Task 4,
   `test_a_malformed_command_or_worktree_is_refused_before_anything_runs` (`protected=["/etc"]`).
3. Exit 0 with findings is findings, not clean, and findings followed by a broken command still raise. Pinned in Task 4,
   `test_findings_of_every_command_are_reported_in_order` (`lint-a` exits 0 with a finding) and
   `test_a_broken_checker_raises` (`findings then a broken command`).
4. A clean check with an attempt folder still writes `findings.json` (`[]\n`), so the brief's pointer never names a
   missing file. Pinned in Task 4, `test_a_clean_check_with_an_attempt_folder_writes_an_empty_findings_list`.
5. A finding message holding non-ASCII or a lone surrogate must not make the `findings.json` write raise. Pinned in
   Task 4, `test_a_finding_that_is_not_ascii_is_written_escaped` (the fake encodes as strict UTF-8, so an unescaped
   surrogate would raise `UnicodeEncodeError` there).

## File Structure

| File | Responsibility in this card |
|---|---|
| `unlit/modules/workflow/domain/errors.py` | `CheckError` |
| `unlit/modules/workflow/application/logic/protected_paths.py` (new) | `PROFILE_FILE`, `protected_entries`, `changed_paths` |
| `unlit/modules/workflow/application/services/check_service.py` (new) | `CheckService.run`, `protected_untouched_gate`, `fix_committed_gate` |
| `tests/fakes/fake_files.py` | optional `links` |
| `tests/modules/workflow/domain/test_errors.py` | unit test of `CheckError` |
| `tests/modules/workflow/application/logic/test_protected_paths.py` (new) | unit tests of the pure rules |
| `tests/modules/workflow/application/ports/test_files.py` | integration test of the fake's links |
| `tests/modules/workflow/application/services/test_check_service.py` (new) | integration tests of the service |

## Commit trailer

Every commit of this card carries the `Plan-Hash` trailer of the `docs:` commit that added this plan. Each commit step
below reads it first:

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/06-1-3-workflow-the-851865d0.md | sed -n 's/^Plan-Hash: //p')
test -n "$HASH"
```

If `test -n "$HASH"` fails, stop and report: the plan was not committed by the workflow's `docs_commit` step.

---

### Task 1: `CheckError`

**Files:**
- Modify: `unlit/modules/workflow/domain/errors.py` (add the class right after `VerifyError`)
- Test: `tests/modules/workflow/domain/test_errors.py` (import list at the top; new test right after
  `test_a_verify_error_names_its_argv`)

**Interfaces:**
- Consumes: nothing.
- Produces: `CheckError(message: str, *, argv: list[str])`, a `RuntimeError` with `.message: str`, `.argv: list[str]`
  (a copy), `str(error) == f"{message} (argv={argv!r})"`. Task 4 raises it.

- [ ] **Step 1: Write the failing test**

In `tests/modules/workflow/domain/test_errors.py`, add `CheckError` to the import list, keeping it alphabetical:

```python
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    BoardError,
    BoardLockError,
    CheckError,
    CheckpointMismatch,
    EngineError,
    Escalated,
    GitError,
    JournalBusy,
    LaunchFailed,
    LimitWaitInterrupted,
    MergeInProgressError,
    Parked,
    PartlyIgnoredDocumentsError,
    RecordedRunUnreadable,
    RepositoryLockTimeoutError,
    RoleBundleError,
    UntaggedDocumentsError,
    VerifyError,
    WorkflowError,
)
```

Then add, right after `test_a_verify_error_names_its_argv`:

```python
def test_check_error_keeps_message_and_a_copy_of_argv():
    argv = ["lint", "--json"]
    error = CheckError("lint exited 2 but reported no finding", argv=argv)
    argv.append("--later")
    assert (error.message, error.argv) == ("lint exited 2 but reported no finding", ["lint", "--json"])
    assert str(error) == "lint exited 2 but reported no finding (argv=['lint', '--json'])"
    assert isinstance(error, RuntimeError)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `timeout 600 uv run pytest tests/modules/workflow/domain/test_errors.py -q`
Expected: FAIL, collection error `ImportError: cannot import name 'CheckError'`.

- [ ] **Step 3: Write minimal implementation**

In `unlit/modules/workflow/domain/errors.py`, right after the `VerifyError` class:

```python
class CheckError(RuntimeError):
    """A checker command that could not be run, or that did not print a findings document a check can trust.

    `message` says why; `argv` is a copy of the command's argument list. The text is `"<message> (argv=<argv repr>)"`.
    """

    def __init__(self, message: str, *, argv: list[str]) -> None:
        self.message = message
        self.argv = list(argv)
        super().__init__(f"{message} (argv={self.argv!r})")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `timeout 600 uv run pytest tests/modules/workflow/domain/test_errors.py -q`
Expected: PASS.

- [ ] **Step 5: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/06-1-3-workflow-the-851865d0.md | sed -n 's/^Plan-Hash: //p')
test -n "$HASH"
git add unlit/modules/workflow/domain/errors.py tests/modules/workflow/domain/test_errors.py
git commit -m "workflow: a checker that cannot be trusted raises CheckError" -m "Plan-Hash: $HASH"
```

---

### Task 2: The protected-path rules

**Files:**
- Create: `unlit/modules/workflow/application/logic/protected_paths.py`
- Test: `tests/modules/workflow/application/logic/test_protected_paths.py` (new; unit tier, imports
  `application/logic/` only)

**Interfaces:**
- Consumes: nothing.
- Produces (used by Task 4):
  - `PROFILE_FILE: str = "unlit.toml"`
  - `protected_entries(protected: object) -> list[str]`
  - `changed_paths(before: Mapping[str, str], after: Mapping[str, str]) -> list[str]`

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/application/logic/test_protected_paths.py`:

```python
import re

import pytest

from unlit.modules.workflow.application.logic.protected_paths import PROFILE_FILE, changed_paths, protected_entries


def test_the_profile_file_is_always_first_and_listed_once():
    assert PROFILE_FILE == "unlit.toml"
    assert protected_entries(()) == ["unlit.toml"]
    assert protected_entries(("a", "unlit.toml")) == ["unlit.toml", "a"]
    assert protected_entries(["unlit.toml/", "a"]) == ["unlit.toml", "a"]


def test_a_trailing_slash_changes_nothing_and_duplicates_are_dropped():
    assert protected_entries(("architecture/", "architecture", "b//")) == ["unlit.toml", "architecture", "b"]


def test_entries_keep_their_order():
    assert protected_entries(["pyproject.toml", "architecture", "docs/project/"]) == [
        "unlit.toml",
        "pyproject.toml",
        "architecture",
        "docs/project",
    ]
    assert protected_entries(entry for entry in ("b", "a")) == ["unlit.toml", "b", "a"]


@pytest.mark.parametrize("protected", [
    pytest.param((), id="nothing"),
    pytest.param(("architecture/", "architecture", "b//"), id="slashes and duplicates"),
    pytest.param(["unlit.toml", "x", "unlit.toml/"], id="the profile file listed again"),
])
def test_protected_entries_is_idempotent(protected):
    once = protected_entries(protected)
    assert protected_entries(once) == once


@pytest.mark.parametrize("protected, message", [
    pytest.param("a", "the protected paths need a list of relative paths, got 'a'", id="a string"),
    pytest.param(b"a", "the protected paths need a list of relative paths, got b'a'", id="bytes"),
    pytest.param(3, "the protected paths need a list of relative paths, got 3", id="not iterable"),
])
def test_a_string_or_non_iterable_is_refused(protected, message):
    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        protected_entries(protected)
    assert str(raised.value) == message


@pytest.mark.parametrize("entry, shown", [
    pytest.param(3, "3", id="not a string"),
    pytest.param("", "''", id="empty"),
    pytest.param("  ", "'  '", id="blank"),
    pytest.param("/", "'/'", id="the root, named as given"),
    pytest.param("/etc", "'/etc'", id="absolute"),
    pytest.param("../x", "'../x'", id="a leading dot dot"),
    pytest.param("a/../b", "'a/../b'", id="an inner dot dot"),
])
def test_an_entry_that_is_not_a_relative_path_inside_is_refused(entry, shown):
    message = f"a protected path must be a relative path inside the repository, got {shown}"
    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        protected_entries(["fine", entry, "/also-bad"])
    assert str(raised.value) == message


def test_changed_paths_names_changed_added_and_removed_sorted():
    before = {"b": "1", "c": "2", "a": "3"}
    after = {"b": "9", "a": "3", "d": "4"}
    assert changed_paths(before, after) == ["b", "c", "d"]


@pytest.mark.parametrize("before, after", [
    pytest.param({}, {}, id="both empty"),
    pytest.param({"a": "1", "b": "2"}, {"b": "2", "a": "1"}, id="same keys in another order"),
])
def test_equal_fingerprints_have_no_changed_path(before, after):
    assert changed_paths(before, after) == []
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `timeout 600 uv run pytest tests/modules/workflow/application/logic/test_protected_paths.py -q`
Expected: FAIL, collection error `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.protected_paths'`.

- [ ] **Step 3: Write minimal implementation**

Create `unlit/modules/workflow/application/logic/protected_paths.py`:

```python
"""Which paths a check protects from its fixer, and which of them differ between two fingerprints."""

from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath

PROFILE_FILE = "unlit.toml"
"""The repository's profile, protected by every check."""


def _entry(entry: object) -> str:
    if isinstance(entry, str):
        text = entry.rstrip("/")
        path = PurePosixPath(text)
        if text.strip() != "" and not path.is_absolute() and ".." not in path.parts:
            return text
    raise ValueError(f"a protected path must be a relative path inside the repository, got {entry!r}")


def protected_entries(protected: object) -> list[str]:
    """`PROFILE_FILE`, then each entry of `protected` in order, every trailing `/` removed, each once.

    Raises `ValueError` when `protected` is a `str`, `bytes`, `bytearray` or not iterable, and for the first entry that is
    not a string, is blank once its trailing `/` are removed, is absolute or has a `..` part, naming that entry as given.
    Applying it to its own answer gives that answer again.
    """
    if isinstance(protected, (str, bytes, bytearray)) or not isinstance(protected, Iterable):
        raise ValueError(f"the protected paths need a list of relative paths, got {protected!r}")
    entries = [PROFILE_FILE]
    for entry in protected:
        text = _entry(entry)
        if text not in entries:
            entries.append(text)
    return entries


def changed_paths(before: Mapping[str, str], after: Mapping[str, str]) -> list[str]:
    """Every key of `before` or `after` that the other lacks or holds with another value, sorted, each once."""
    keys = {*before, *after}
    return sorted(key for key in keys if key not in before or key not in after or before[key] != after[key])
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `timeout 600 uv run pytest tests/modules/workflow/application/logic/test_protected_paths.py -q`
Expected: PASS (all cases).

- [ ] **Step 5: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/06-1-3-workflow-the-851865d0.md | sed -n 's/^Plan-Hash: //p')
test -n "$HASH"
git add unlit/modules/workflow/application/logic/protected_paths.py tests/modules/workflow/application/logic/test_protected_paths.py
git commit -m "workflow: the protected paths of a check and the ones a fixer changed" -m "Plan-Hash: $HASH"
```

---

### Task 3: `FakeFiles` follows links when given them

**Files:**
- Modify: `tests/fakes/fake_files.py` (whole file shown below)
- Test: `tests/modules/workflow/application/ports/test_files.py` (append one test at the end; the existing tests stay
  unchanged)

**Interfaces:**
- Consumes: nothing.
- Produces (used by Task 4): `FakeFiles(files=None, folders=(), refused=None, links: Mapping[Path, Path] | None = None)`;
  `fake.links: dict[Path, Path]`. With `links`, `real_path`, `is_folder`, `is_file`, `list_names` and `read_bytes`
  follow them; a link's name is listed by its parent folder. With no `links`, every answer and record is as today.

- [ ] **Step 1: Write the failing test**

Append to `tests/modules/workflow/application/ports/test_files.py`:

```python
def test_fake_files_follows_links_when_given_them():
    real = Path("/l/real")
    wt = Path("/l/wt")
    fake = FakeFiles(
        files={real / "a.md": b"A"},
        folders=[wt],
        links={wt / "link": real, wt / "twice": wt / "link", wt / "file": real / "a.md"},
    )
    port: Files = fake

    assert port.real_path(wt / "link" / "a.md") == real / "a.md"
    assert port.real_path(wt / "twice") == real
    assert port.real_path(wt / "file") == real / "a.md"
    assert port.real_path(wt / "plain") == wt / "plain"
    assert (port.is_folder(wt / "link"), port.is_file(wt / "link")) == (True, False)
    assert (port.is_folder(wt / "file"), port.is_file(wt / "file")) == (False, True)
    assert port.is_file(wt / "twice" / "a.md") is True
    assert port.list_names(wt) == ["file", "link", "twice"]
    assert port.list_names(wt / "twice") == ["a.md"]
    assert port.read_bytes(wt / "twice" / "a.md") == b"A"
    assert port.read_bytes(wt / "file") == b"A"
    assert fake.listed == [wt, wt / "twice"]
    assert fake.read == [wt / "twice" / "a.md", wt / "file"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `timeout 600 uv run pytest tests/modules/workflow/application/ports/test_files.py -q`
Expected: FAIL in `test_fake_files_follows_links_when_given_them` with `TypeError: FakeFiles.__init__() got an unexpected keyword argument 'links'`; every other test in the file passes.

- [ ] **Step 3: Write minimal implementation**

Replace `tests/fakes/fake_files.py` with:

```python
import os
from collections.abc import Iterable, Mapping
from pathlib import Path

_LINK_HOPS = 40


class FakeFiles:
    """`Files` in memory. `links` maps a symlink's path to its target. `real_path` is `os.path.normpath` of the path with
    the longest link that is the path or one of its parents replaced by its target, repeated until no link applies or
    40 times; with no `links` it is `os.path.normpath` of the path. A link's name is listed by its parent folder. With
    `links`, `is_folder`, `is_file`, `list_names` and `read_bytes` answer for that resolved path; `read_text`,
    `append_text` and `same_place` never follow a link, and `same_place` compares the two paths with
    `os.path.normpath`. `asked` holds every `is_folder`, `is_file`, `real_path` and `same_place` question, in order;
    `read` every path `read_text` or `read_bytes` was given, and `listed` every folder `list_names` was given, each as
    given, as do the paths the errors name."""

    def __init__(
        self,
        files: Mapping[Path, bytes | str] | None = None,
        folders: Iterable[Path] = (),
        refused: Mapping[Path, OSError] | None = None,
        links: Mapping[Path, Path] | None = None,
    ) -> None:
        self.files: dict[Path, bytes] = {}
        self.folders: set[Path] = set()
        self.refused: dict[Path, OSError] = dict(refused or {})
        self.links: dict[Path, Path] = dict(links or {})
        self.listed: list[Path] = []
        self.read: list[Path] = []
        self.asked: list[tuple[str, ...]] = []
        for folder in folders:
            self.mkdir(folder)
        for path, data in (files or {}).items():
            self.write(path, data)
        for link in self.links:
            self.mkdir(link.parent)

    def write(self, path: Path, data: bytes | str) -> None:
        self.files[path] = data.encode("utf-8") if isinstance(data, str) else bytes(data)
        self.mkdir(path.parent)

    def mkdir(self, folder: Path) -> None:
        self.folders.update({folder, *folder.parents})

    def _resolved(self, path: Path) -> Path:
        current = Path(os.path.normpath(path))
        for _ in range(_LINK_HOPS):
            link = next((place for place in (current, *current.parents) if place in self.links), None)
            if link is None:
                break
            current = Path(os.path.normpath(self.links[link] / current.relative_to(link)))
        return current

    def _place(self, path: Path) -> Path:
        return self._resolved(path) if self.links else path

    def list_names(self, folder: Path) -> list[str]:
        self.listed.append(folder)
        if folder in self.refused:
            raise self.refused[folder]
        place = self._place(folder)
        if place in self.files:
            raise NotADirectoryError(20, "Not a directory", str(folder))
        if place not in self.folders:
            raise FileNotFoundError(2, "No such file or directory", str(folder))
        entries = {*self.files, *self.folders, *self.links}
        return sorted(path.name for path in entries if path.parent == place and path != place)

    def read_text(self, path: Path) -> str:
        self.read.append(path)
        if path in self.refused:
            raise self.refused[path]
        if path in self.folders:
            raise IsADirectoryError(21, "Is a directory", str(path))
        if path not in self.files:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return self.files[path].decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")

    def append_text(self, path: Path, text: str) -> None:
        if path in self.refused:
            raise self.refused[path]
        if path in self.folders:
            raise IsADirectoryError(21, "Is a directory", str(path))
        if path.parent not in self.folders:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        self.files[path] = self.files.get(path, b"") + text.encode("utf-8")

    def is_folder(self, path: Path) -> bool:
        self.asked.append(("is_folder", str(path)))
        return self._resolved(path) in self.folders

    def same_place(self, first: Path, second: Path) -> bool:
        self.asked.append(("same_place", str(first), str(second)))
        return os.path.normpath(first) == os.path.normpath(second)

    def real_path(self, path: Path) -> Path:
        self.asked.append(("real_path", str(path)))
        return self._resolved(path)

    def is_file(self, path: Path) -> bool:
        self.asked.append(("is_file", str(path)))
        return self._resolved(path) in self.files

    def read_bytes(self, path: Path) -> bytes:
        self.read.append(path)
        if path in self.refused:
            raise self.refused[path]
        place = self._place(path)
        if place not in self.files:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return self.files[place]
```

Notes for the implementer: with `self.links` empty, `_resolved(path)` is exactly `Path(os.path.normpath(path))`, so
`is_folder`, `is_file` and `real_path` answer as before; `_place` returns the path untouched, so `list_names` and
`read_bytes` do not start to normalise; `self.links` adds no name to any listing.

- [ ] **Step 4: Run the fake's tests and every test that uses the fake**

Run: `timeout 600 uv run pytest tests/modules/workflow/application/ports/test_files.py -q`
Expected: PASS (the new test and every existing one).

Run: `timeout 900 uv run pytest -q`
Expected: PASS (no other test changes behaviour: none passes `links`).

- [ ] **Step 5: Run the other gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/06-1-3-workflow-the-851865d0.md | sed -n 's/^Plan-Hash: //p')
test -n "$HASH"
git add tests/fakes/fake_files.py tests/modules/workflow/application/ports/test_files.py
git commit -m "tests: FakeFiles follows symlinks when given them" -m "Plan-Hash: $HASH"
```

---

### Task 4: `CheckService.run`

**Files:**
- Create: `unlit/modules/workflow/application/services/check_service.py`
- Test: `tests/modules/workflow/application/services/test_check_service.py` (new; integration tier, uses the fakes)

**Interfaces:**
- Consumes:
  - Task 1: `CheckError(message: str, *, argv: list[str])` from `unlit.modules.workflow.domain.errors`.
  - Task 2: `protected_entries(protected: object) -> list[str]` from
    `unlit.modules.workflow.application.logic.protected_paths`.
  - Task 3: `FakeFiles(..., links=...)` from `tests.fakes.fake_files`.
  - Existing: `plan_commands(commands) -> list[tuple[object, list[str]]]`, `id_overlay(run_id, card) -> dict[str, str]`
    (`application/logic/command_plan.py`); `display(command, argv) -> str`, `log_section(shown, exit_code, text) -> str`
    (`application/logic/suite_report.py`); `read_findings(stdout) -> list[dict]`, `finding_rows(command, findings) ->
    list[dict]`, `check_report(rows, protected, where=None) -> dict` (`application/logic/findings.py`); the ports
    `CommandRunner`, `SuiteLogs`, `Files`, `GitPort`.
- Produces (used by Task 5 and by card 06.1.5):
  - `CheckService(runner: CommandRunner, logs: SuiteLogs, files: Files, git: GitPort)`
  - `CheckService.run(self, checks: object, worktree: object, protected: object = (), *, log_dir: Path | None = None,
    run_id: str | None = None, card: str | None = None) -> dict[str, object]`
  - private helpers Task 5 reuses: `self._worktree(worktree: object, name: str) -> str` and
    `self._fingerprint(worktree: str, entries: list[str]) -> dict[str, str]`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/application/services/test_check_service.py`:

```python
"""Integration: `CheckService` over a fake runner, fake logs, fake files and a fake git."""

import hashlib
import inspect
import json
import re
from pathlib import Path

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import CheckError

WT = "/case/wt"
ROOT = Path(WT)
OUTSIDE = Path("/case/outside")
LOGS = Path("/case/run/check.1")
PROFILE = b"[verify]\ncommands = []\n"
NONE_FOUND = CommandResult(0, '{"findings": []}\n', "")
ONE_FINDING = '{"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}\n'
TWO_FINDINGS = '{"findings": [{"message": "too long", "file": "b.py"}, {"message": "no docstring", "fix": "add one"}]}\n'
ROWS = [
    {"command": "lint-a", "message": "unused import", "file": "a.py", "line": 3, "rule": "F401", "fix": None, "hint": None},
    {"command": "lint-b --json", "message": "too long", "file": "b.py", "line": None, "rule": None, "fix": None, "hint": None},
    {"command": "lint-b --json", "message": "no docstring", "file": None, "line": None, "rule": None, "fix": "add one",
     "hint": None},
]
BRIEF = "3 finding(s) from the check:\n- a.py:3: unused import [F401]\n- b.py: too long\n- no docstring Fix: add one"
NOT_A_DOCUMENT = 'lint printed no findings document (one JSON object with a "findings" list): '
PROTECTED = ("architecture/", "missing", "pyproject.toml", "linked", "architecture/sub")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def a_runner(*answers) -> FakeCommandRunner:
    return FakeCommandRunner([*answers, ([], NONE_FOUND)], directories=[WT])


def two_linters() -> FakeCommandRunner:
    return a_runner((["lint-a"], CommandResult(0, ONE_FINDING, "")), (["lint-b"], CommandResult(1, TWO_FINDINGS, "b warned\n")))


def a_service(runner=None, logs=None, files=None, git=None) -> CheckService:
    return CheckService(
        runner if runner is not None else a_runner(),
        logs if logs is not None else FakeSuiteLogs([LOGS]),
        files if files is not None else FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS]),
        git if git is not None else FakeGitPort(),
    )


def a_tree() -> FakeFiles:
    return FakeFiles(
        files={
            ROOT / "unlit.toml": PROFILE,
            ROOT / "architecture" / "rules.md": b"rules",
            ROOT / "architecture" / "sub" / "deep.md": b"deep",
            ROOT / "pyproject.toml": b"project",
            OUTSIDE / "secret.md": b"secret",
        },
        links={
            ROOT / "architecture" / "escape": OUTSIDE,
            ROOT / "architecture" / "loop": ROOT / "architecture",
            ROOT / "architecture" / "shared.md": OUTSIDE / "secret.md",
            ROOT / "linked": OUTSIDE,
        },
    )


def test_run_takes_the_keyword_only_options_after_protected():
    parameters = inspect.signature(CheckService.run).parameters
    shape = [(name, parameter.kind.name, parameter.default) for name, parameter in parameters.items()]
    assert shape == [
        ("self", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("checks", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("worktree", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("protected", "POSITIONAL_OR_KEYWORD", ()),
        ("log_dir", "KEYWORD_ONLY", None),
        ("run_id", "KEYWORD_ONLY", None),
        ("card", "KEYWORD_ONLY", None),
    ]


def test_a_clean_check_reports_clean_and_the_fingerprint():
    report = a_service().run(["lint"], WT)

    assert report == {"clean": True, "count": 0, "findings": [], "detail": "", "protected": {"unlit.toml": sha(PROFILE)}}
    assert list(report) == ["clean", "count", "findings", "detail", "protected"]
    assert a_service(files=FakeFiles(folders=[ROOT])).run(["lint"], WT)["protected"] == {}


def test_findings_of_every_command_are_reported_in_order():
    runner = two_linters()

    report = a_service(runner).run(["lint-a", "lint-b --json"], WT)

    assert [call[0] for call in runner.calls] == [["lint-a"], ["lint-b", "--json"]]
    assert report == {"clean": False, "count": 3, "findings": ROWS, "detail": BRIEF, "protected": {"unlit.toml": sha(PROFILE)}}


@pytest.mark.parametrize("commands, answers, message, argv, ran", [
    pytest.param(["lint", "after"], [(["lint"], CommandResult(0, "oops\n", ""))],
                 NOT_A_DOCUMENT + "the output is not JSON: Expecting value: line 1 column 1 (char 0)", ["lint"], [["lint"]],
                 id="not json on exit 0"),
    pytest.param(["lint", "after"], [(["lint"], CommandResult(1, '{"other": []}\n', ""))],
                 NOT_A_DOCUMENT + 'it has no "findings" key', ["lint"], [["lint"]], id="no findings key on exit 1"),
    pytest.param(["lint", "after"], [(["lint"], CommandResult(2, '{"findings": []}\n', "boom\n"))],
                 "lint exited 2 but reported no finding", ["lint"], [["lint"]], id="non-zero with no finding"),
    pytest.param(["lint", "after"], [(["lint"], CommandResult.timed_out(600.0, "", ""))],
                 NOT_A_DOCUMENT + "the output is empty", ["lint"], [["lint"]], id="timed out with nothing printed"),
    pytest.param(["lint", "after"], [(["lint"], FileNotFoundError(2, "No such file or directory", "lint"))],
                 "could not run lint: [Errno 2] No such file or directory: 'lint'", ["lint"], [["lint"]],
                 id="cannot start"),
    pytest.param(["lint-a", "lint", "after"],
                 [(["lint-a"], CommandResult(0, ONE_FINDING, "")), (["lint"], CommandResult(3, "", ""))],
                 NOT_A_DOCUMENT + "the output is empty", ["lint"], [["lint-a"], ["lint"]],
                 id="findings then a broken command"),
])
def test_a_broken_checker_raises(commands, answers, message, argv, ran):
    runner = a_runner(*answers)
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE})

    with pytest.raises(CheckError) as raised:
        a_service(runner, files=files).run(commands, WT)

    assert (raised.value.message, raised.value.argv) == (message, argv)
    assert [call[0] for call in runner.calls] == ran
    assert files.read == []


@pytest.mark.parametrize("arguments, message", [
    pytest.param(dict(worktree=3), "check.run needs an absolute worktree path, got 3", id="a worktree that is not a path"),
    pytest.param(dict(worktree="  "), "check.run needs an existing absolute worktree directory, got '  '",
                 id="a blank worktree"),
    pytest.param(dict(worktree="case/wt"), "check.run needs an existing absolute worktree directory, got 'case/wt'",
                 id="a relative worktree"),
    pytest.param(dict(worktree="/case/missing"),
                 "check.run needs an existing absolute worktree directory, got '/case/missing'", id="a missing worktree"),
    pytest.param(dict(checks="lint"), "verify.run_suite needs a sequence of commands, got 'lint'", id="checks as a string"),
    pytest.param(dict(checks=["lint 'unclosed"]),
                 "verify.run_suite could not split command \"lint 'unclosed\": No closing quotation",
                 id="a command that cannot be split"),
    pytest.param(dict(checks=[]), "check.run needs at least one checker command, got []", id="no command"),
    pytest.param(dict(checks=["", "  "]), "check.run needs at least one checker command, got ['', '  ']",
                 id="only blank commands"),
    pytest.param(dict(run_id=3), "verify.run_suite needs run_id to be a string, got 3", id="a run id not a string"),
    pytest.param(dict(card=["c"]), "verify.run_suite needs card to be a string, got ['c']", id="a card not a string"),
    pytest.param(dict(protected="architecture"),
                 "the protected paths need a list of relative paths, got 'architecture'", id="protected as a string"),
    pytest.param(dict(protected=["/etc"]),
                 "a protected path must be a relative path inside the repository, got '/etc'", id="an absolute entry"),
])
def test_a_malformed_command_or_worktree_is_refused_before_anything_runs(arguments, message):
    runner = a_runner()
    logs = FakeSuiteLogs([LOGS])
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS])
    call = {"checks": ["lint"], "worktree": WT, **arguments}

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        a_service(runner, logs, files).run(call.pop("checks"), call.pop("worktree"), log_dir=LOGS, **call)

    assert str(raised.value) == message
    assert (runner.calls, logs.asked, files.read, files.asked) == ([], [], [], [])


def test_a_check_with_an_attempt_folder_writes_its_logs_and_findings():
    logs = FakeSuiteLogs([LOGS])
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS])

    report = a_service(two_linters(), logs, files).run(["lint-a", "lint-b --json"], WT, log_dir=LOGS)

    assert logs.asked == [LOGS, LOGS, LOGS]
    assert logs.files == {
        LOGS / "stdout.log": "==> lint-a (exit 0)\n" + ONE_FINDING + "==> lint-b --json (exit 1)\n" + TWO_FINDINGS,
        LOGS / "stderr.log": "==> lint-a (exit 0)\n" + "==> lint-b --json (exit 1)\nb warned\n",
    }
    assert files.files[LOGS / "findings.json"] == (json.dumps(ROWS, indent=2) + "\n").encode("utf-8")
    assert report["findings"] == ROWS
    assert report["detail"] == BRIEF + "\nAll of them: /case/run/check.1/findings.json"


def test_a_clean_check_with_an_attempt_folder_writes_an_empty_findings_list():
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS])

    report = a_service(files=files).run(["lint"], WT, log_dir=LOGS)

    assert report["clean"] is True
    assert report["detail"] == ""
    assert files.files[LOGS / "findings.json"] == b"[]\n"


def test_a_broken_checker_keeps_its_log_section_and_writes_no_findings():
    logs = FakeSuiteLogs([LOGS])
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS])
    runner = a_runner((["lint"], CommandResult(2, '{"findings": []}\n', "boom\n")))

    with pytest.raises(CheckError):
        a_service(runner, logs, files).run(["lint"], WT, log_dir=LOGS)

    assert logs.files == {
        LOGS / "stdout.log": '==> lint (exit 2)\n{"findings": []}\n',
        LOGS / "stderr.log": "==> lint (exit 2)\nboom\n",
    }
    assert LOGS / "findings.json" not in files.files


def test_a_finding_that_is_not_ascii_is_written_escaped():
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE}, folders=[LOGS])
    runner = a_runner((["lint"], CommandResult(1, '{"findings": [{"message": "caf\\u00e9 \\udcff"}]}\n', "")))

    report = a_service(runner, files=files).run(["lint"], WT, log_dir=LOGS)

    assert report["findings"][0]["message"] == "caf\u00e9 \udcff"
    written = files.files[LOGS / "findings.json"]
    assert b'"message": "caf\\u00e9 \\udcff"' in written
    assert written.isascii()


@pytest.mark.parametrize("worktree, ids, env", [
    pytest.param(WT, dict(run_id="r1", card="c1"), {"UNLIT_RUN_ID": "r1", "UNLIT_CARD_ID": "c1"}, id="both ids"),
    pytest.param(WT, dict(card="c1"), {"UNLIT_CARD_ID": "c1"}, id="only the card"),
    pytest.param(WT, dict(), None, id="no ids"),
    pytest.param(f"  {WT} ", dict(run_id=" ", card=None), None, id="a padded worktree and blank ids"),
])
def test_each_command_gets_the_run_and_card_ids(worktree, ids, env):
    runner = a_runner()

    a_service(runner).run(["lint", "lint-b --json"], worktree, **ids)

    assert runner.calls == [(["lint"], WT, env), (["lint-b", "--json"], WT, env)]


def test_the_fingerprint_covers_files_and_folders_and_stays_inside_the_worktree():
    files = a_tree()

    report = a_service(files=files).run(["lint"], WT, PROTECTED)

    assert report["protected"] == {
        "architecture/rules.md": sha(b"rules"),
        "architecture/shared.md": sha(b"secret"),
        "architecture/sub/deep.md": sha(b"deep"),
        "pyproject.toml": sha(b"project"),
        "unlit.toml": sha(PROFILE),
    }
    assert list(report["protected"]) == sorted(report["protected"])
    assert files.listed == [ROOT / "architecture", ROOT / "architecture" / "sub", ROOT / "architecture" / "sub"]


def test_a_protected_entry_spelled_with_dots_or_doubled_slashes_keys_as_a_walk_would():
    files = FakeFiles(files={ROOT / "unlit.toml": PROFILE, ROOT / "a" / "b.md": b"b", ROOT / "c.md": b"c"})

    report = a_service(files=files).run(["lint"], WT, ["./c.md", "a//b.md"])

    assert report["protected"] == {"a/b.md": sha(b"b"), "c.md": sha(b"c"), "unlit.toml": sha(PROFILE)}
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest tests/modules/workflow/application/services/test_check_service.py -q`
Expected: FAIL, collection error `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.services.check_service'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/workflow/application/services/check_service.py`:

```python
import hashlib
import json
from pathlib import Path, PurePath, PurePosixPath

from unlit.modules.workflow.application.logic.command_plan import id_overlay, plan_commands
from unlit.modules.workflow.application.logic.findings import check_report, finding_rows, read_findings
from unlit.modules.workflow.application.logic.protected_paths import protected_entries
from unlit.modules.workflow.application.logic.suite_report import display, log_section
from unlit.modules.workflow.application.ports.command_runner import CommandRunner
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.suite_logs import SuiteLogs
from unlit.modules.workflow.domain.errors import CheckError


class CheckService:
    """Runs a check's checker commands in a worktree and reports their findings and a fingerprint of the protected
    paths."""

    def __init__(self, runner: CommandRunner, logs: SuiteLogs, files: Files, git: GitPort) -> None:
        self._runner = runner
        self._logs = logs
        self._files = files
        self._git = git

    def _worktree(self, worktree: object, name: str) -> str:
        if not isinstance(worktree, (str, PurePath)):
            raise ValueError(f"{name} needs an absolute worktree path, got {worktree!r}")
        text = str(worktree).strip()
        if text == "" or not PurePath(text).is_absolute() or not self._runner.is_directory(text):
            raise ValueError(f"{name} needs an existing absolute worktree directory, got {worktree!r}")
        return text

    def run(
        self,
        checks: object,
        worktree: object,
        protected: object = (),
        *,
        log_dir: Path | None = None,
        run_id: str | None = None,
        card: str | None = None,
    ) -> dict[str, object]:
        """Run every command of `checks` in `worktree`, in order, and report `{"clean", "count", "findings", "detail",
        "protected"}` (exactly those keys, in that order), as `check_report` builds it.

        Before anything runs, each a `ValueError`: a `worktree` that is not a string or path, or not an existing
        absolute folder once stripped; a malformed `checks` (the planner's own error); no command left once blank ones
        are dropped; a malformed `run_id` or `card`; a malformed `protected`. Every command gets `UNLIT_RUN_ID` and
        `UNLIT_CARD_ID` for the ids that are present, and no overlay when none is.

        A command that prints a findings document adds a row per finding, whatever its exit code; one that exits 0 with
        no finding adds nothing. A command that cannot be started, prints no findings document, or exits non-zero with no
        finding raises `CheckError` naming it and its argv, and no later command runs. `protected` holds, once every
        command ran, the sha256 of every regular file at or under `unlit.toml` and each entry of `protected`, keyed by
        its posix path relative to the worktree and sorted; a missing entry adds nothing, and a folder that resolves
        outside the worktree, or to a folder already being walked, is not entered.

        With `log_dir`, both logs are started before the first command (their `OSError` propagates), each command that
        ran appends its sections before it is judged, the detail ends by naming `<log_dir>/findings.json`, and the
        report's findings are written there as indented ASCII JSON and a newline, `[]` when clean. Nothing is written
        there when a command raises.
        """
        text = self._worktree(worktree, "check.run")
        planned = plan_commands(checks)
        if not planned:
            raise ValueError(f"check.run needs at least one checker command, got {checks!r}")
        overlay = id_overlay(run_id, card)
        entries = protected_entries(protected)
        if log_dir is not None:
            self._logs.start(log_dir)
        rows: list[dict[str, object]] = []
        for command, argv in planned:
            rows.extend(self._findings(display(command, argv), argv, text, overlay, log_dir))
        report = check_report(rows, self._fingerprint(text, entries), str(log_dir) if log_dir is not None else None)
        if log_dir is not None:
            self._files.append_text(log_dir / "findings.json", json.dumps(report["findings"], indent=2) + "\n")
        return report

    def _findings(
        self, shown: str, argv: list[str], text: str, overlay: dict[str, str], log_dir: Path | None
    ) -> list[dict[str, object]]:
        try:
            result = self._runner.run(argv, text, overlay or None)
        except (FileNotFoundError, PermissionError, NotADirectoryError) as error:
            raise CheckError(f"could not run {shown}: {error}", argv=argv) from error
        if log_dir is not None:
            self._logs.append(
                log_dir,
                log_section(shown, result.exit_code, result.stdout),
                log_section(shown, result.exit_code, result.stderr),
            )
        try:
            findings = read_findings(result.stdout)
        except ValueError as error:
            raise CheckError(
                f'{shown} printed no findings document (one JSON object with a "findings" list): {error}', argv=argv
            ) from error
        if not findings and result.exit_code != 0:
            raise CheckError(f"{shown} exited {result.exit_code} but reported no finding", argv=argv)
        return finding_rows(shown, findings)

    def _fingerprint(self, worktree: str, entries: list[str]) -> dict[str, str]:
        base = Path(worktree)
        root = self._files.real_path(base)
        prints: dict[str, str] = {}
        for entry in entries:
            path = base / entry
            if self._files.is_file(path):
                prints[PurePosixPath(entry).as_posix()] = self._digest(path)
            elif self._files.is_folder(path):
                self._walk(path, PurePosixPath(entry), root, (), prints)
        return dict(sorted(prints.items()))

    def _walk(
        self, folder: Path, key: PurePosixPath, root: Path, walking: tuple[Path, ...], prints: dict[str, str]
    ) -> None:
        real = self._files.real_path(folder)
        if not real.is_relative_to(root) or real in walking:
            return
        for name in sorted(self._files.list_names(folder)):
            child = folder / name
            if self._files.is_file(child):
                prints[(key / name).as_posix()] = self._digest(child)
            elif self._files.is_folder(child):
                self._walk(child, key / name, root, (*walking, real), prints)

    def _digest(self, path: Path) -> str:
        return hashlib.sha256(self._files.read_bytes(path)).hexdigest()
```

Notes for the implementer:
- `Path.is_relative_to(root)` is `True` for `root` itself, so the worktree's own folder is walked.
- "Blank ones are dropped" is `plan_commands`' own rule (it keeps a none-like command such as `"none"` as a command,
  as `verify` does); `run` refuses only when `plan_commands` answers `[]`.
- The fingerprint is taken only after the loop, so a broken checker raises before any protected file is read.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest tests/modules/workflow/application/services/test_check_service.py -q`
Expected: PASS (every test and case).

- [ ] **Step 5: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` reports a finding under `strict:` for the new file, fix it by its `fix:`
line (never by loosening the profile).

- [ ] **Step 6: Check that `xarch` is named nowhere under `unlit/`**

Run: `grep -rn "xarch" unlit/ ; test $? -eq 1`
Expected: no output, exit status 0 from `test`.

- [ ] **Step 7: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/06-1-3-workflow-the-851865d0.md | sed -n 's/^Plan-Hash: //p')
test -n "$HASH"
git add unlit/modules/workflow/application/services/check_service.py tests/modules/workflow/application/services/test_check_service.py
git commit -m "workflow: the check service runs checkers and fingerprints the protected paths" -m "Plan-Hash: $HASH"
```

---

### Task 5: The two fixer gates

**Files:**
- Modify: `unlit/modules/workflow/application/services/check_service.py` (imports; two new methods after `run`)
- Test: `tests/modules/workflow/application/services/test_check_service.py` (imports; tests appended at the end)

**Interfaces:**
- Consumes:
  - Task 2: `changed_paths(before, after) -> list[str]`.
  - Task 4: `CheckService`, `self._worktree(worktree, name) -> str`, `self._fingerprint(worktree: str, entries: list[str])
    -> dict[str, str]`, the test helpers `a_service`, `a_tree`, `a_runner`, `PROTECTED`, `PROFILE`, `ROOT`, `WT`.
  - Existing: `dirty_paths(status: str) -> list[str]` from `application/logic/merge_gate.py`; `GitError` from
    `domain/errors.py`; `FakeGitPort` from `tests/fakes/fake_git.py`.
- Produces (used by card 06.1.5):
  - `CheckService.protected_untouched_gate(self, check: object, worktree: object, protected: object) -> dict[str, str] | None`
  - `CheckService.fix_committed_gate(self, worktree: object) -> dict[str, str] | None`

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/services/test_check_service.py`, change the errors import to:

```python
from unlit.modules.workflow.domain.errors import CheckError, GitError
```

add these constants right after `PROTECTED = ...`:

```python
STATUS = ("-C", WT, "status", "--porcelain", "--untracked-files=all")
NO_FINGERPRINT = {
    "blocked": "protected",
    "detail": "the check holds no fingerprint of the protected paths, so nothing the fixer did is accepted.",
}
```

and append at the end of the file:

```python
def test_a_changed_added_or_removed_protected_path_fails_the_fix():
    files = a_tree()
    check = a_service(files=files).run(["lint"], WT, PROTECTED)
    files.write(ROOT / "architecture" / "rules.md", b"rules, edited")
    files.write(ROOT / "architecture" / "new.md", b"new")
    del files.files[ROOT / "pyproject.toml"]
    files.write(ROOT / "unlit.toml", b"[check]\n")

    verdict = a_service(files=files).protected_untouched_gate(check, WT, PROTECTED)

    assert verdict == {
        "blocked": "protected",
        "detail": "the fixer changed protected path(s): architecture/new.md, architecture/rules.md, pyproject.toml, "
        "unlit.toml. Nothing it did is accepted; put those paths back as they were, then resume.",
    }


def test_untouched_protected_paths_pass():
    files = a_tree()
    check = a_service(files=files).run(["lint"], WT, PROTECTED)

    assert a_service(files=files).protected_untouched_gate(check, WT, PROTECTED) is None
    assert a_service(files=FakeFiles(folders=[ROOT])).protected_untouched_gate({"protected": {}}, WT, ()) is None


@pytest.mark.parametrize("check", [
    pytest.param(None, id="no check"),
    pytest.param("text", id="a string"),
    pytest.param({}, id="no protected key"),
    pytest.param({"protected": None}, id="protected none"),
    pytest.param({"protected": ["a"]}, id="protected a list"),
])
def test_a_check_without_a_fingerprint_fails_the_fix(check):
    files = a_tree()

    verdict = a_service(files=files).protected_untouched_gate(check, WT, PROTECTED)

    assert verdict == NO_FINGERPRINT
    assert (files.read, files.listed, files.asked) == ([], [], [])


@pytest.mark.parametrize("worktree, protected, message", [
    pytest.param(3, (), "check.protected_untouched_gate needs an absolute worktree path, got 3", id="not a path"),
    pytest.param("/case/missing", (),
                 "check.protected_untouched_gate needs an existing absolute worktree directory, got '/case/missing'",
                 id="a missing worktree"),
    pytest.param(WT, ["../x"], "a protected path must be a relative path inside the repository, got '../x'",
                 id="an entry outside"),
])
def test_the_protected_gate_refuses_a_bad_worktree_or_protected_list(worktree, protected, message):
    files = a_tree()

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        a_service(files=files).protected_untouched_gate({"protected": {}}, worktree, protected)

    assert str(raised.value) == message
    assert (files.read, files.asked) == ([], [])


def test_a_dirty_tree_fails_the_fix_and_a_clean_one_passes():
    git = FakeGitPort({STATUS: ["", "?? new.py\nM  a.py\n"]})
    service = a_service(git=git)

    assert service.fix_committed_gate(WT) is None
    assert service.fix_committed_gate(WT) == {
        "blocked": "fix",
        "detail": "the fix is not committed, so the branch would not hold it: ?? new.py; M a.py (staged)",
    }
    assert git.calls == [list(STATUS), list(STATUS)]


def test_a_git_error_in_the_commit_gate_propagates():
    error = GitError("fatal: not a git repository", argv=list(STATUS), exit_code=128)

    with pytest.raises(GitError) as raised:
        a_service(git=FakeGitPort({STATUS: error})).fix_committed_gate(WT)

    assert raised.value is error


def test_neither_gate_takes_the_fixers_result():
    protected = list(inspect.signature(CheckService.protected_untouched_gate).parameters)
    committed = list(inspect.signature(CheckService.fix_committed_gate).parameters)

    assert protected == ["self", "check", "worktree", "protected"]
    assert committed == ["self", "worktree"]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest tests/modules/workflow/application/services/test_check_service.py -q`
Expected: FAIL, the seven new tests (and their cases) with `AttributeError: 'CheckService' object has no attribute
'protected_untouched_gate'` (or `'fix_committed_gate'`), and `test_neither_gate_takes_the_fixers_result` with
`AttributeError: type object 'CheckService' has no attribute 'protected_untouched_gate'`; the Task 4 tests still pass.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/application/services/check_service.py`, change the imports to:

```python
import hashlib
import json
from collections.abc import Mapping
from pathlib import Path, PurePath, PurePosixPath

from unlit.modules.workflow.application.logic.command_plan import id_overlay, plan_commands
from unlit.modules.workflow.application.logic.findings import check_report, finding_rows, read_findings
from unlit.modules.workflow.application.logic.merge_gate import dirty_paths
from unlit.modules.workflow.application.logic.protected_paths import changed_paths, protected_entries
from unlit.modules.workflow.application.logic.suite_report import display, log_section
from unlit.modules.workflow.application.ports.command_runner import CommandRunner
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.suite_logs import SuiteLogs
from unlit.modules.workflow.domain.errors import CheckError
```

change the class docstring to:

```python
    """Runs a check's checker commands in a worktree and reports their findings and a fingerprint of the protected
    paths, and judges whether a fixer left those paths as the check found them and committed its fix."""
```

and add, right after `run` (before `_findings`):

```python
    def protected_untouched_gate(self, check: object, worktree: object, protected: object) -> dict[str, str] | None:
        """`None` when the protected paths of `worktree` hash as `check["protected"]` recorded them; otherwise a verdict
        blocked on `protected`.

        A `check` that is not a mapping, or whose `protected` is not a mapping, is blocked with no file read; an empty
        mapping is a fingerprint. Otherwise a `worktree` or `protected` that `run` would refuse raises the same
        `ValueError`, named for this gate, and the detail names every path added, removed or changed, sorted, joined by
        `", "`. An `OSError` reading the paths propagates.
        """
        if not isinstance(check, Mapping) or not isinstance(check.get("protected"), Mapping):
            return {
                "blocked": "protected",
                "detail": "the check holds no fingerprint of the protected paths, so nothing the fixer did is accepted.",
            }
        text = self._worktree(worktree, "check.protected_untouched_gate")
        entries = protected_entries(protected)
        changed = changed_paths(check["protected"], self._fingerprint(text, entries))
        if not changed:
            return None
        return {
            "blocked": "protected",
            "detail": "the fixer changed protected path(s): "
            + ", ".join(changed)
            + ". Nothing it did is accepted; put those paths back as they were, then resume.",
        }

    def fix_committed_gate(self, worktree: object) -> dict[str, str] | None:
        """`None` when `git status --porcelain --untracked-files=all` in `worktree` lists nothing; otherwise a verdict
        blocked on `fix` whose detail names each listed line as `dirty_paths` shows it, joined by `"; "`. A `GitError`
        propagates: never a pass, never a verdict."""
        status = self._git.run(["-C", str(worktree), "status", "--porcelain", "--untracked-files=all"])
        lines = dirty_paths(status)
        if not lines:
            return None
        return {"blocked": "fix", "detail": "the fix is not committed, so the branch would not hold it: " + "; ".join(lines)}
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest tests/modules/workflow/application/services/test_check_service.py -q`
Expected: PASS (every test and case).

- [ ] **Step 5: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Confirm nothing out of scope changed**

Run: `git diff --stat $(git log -1 --format=%H -- docs/superpowers/plans/06-1-3-workflow-the-851865d0.md) -- unlit/bootstrap tests/scenario unlit/modules/workflow/application/controller.py unlit/modules/workflow/adapters`
Expected: no output. The base is this plan's `docs:` commit, so earlier cards' changes on the branch are not counted.

- [ ] **Step 7: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/06-1-3-workflow-the-851865d0.md | sed -n 's/^Plan-Hash: //p')
test -n "$HASH"
git add unlit/modules/workflow/application/services/check_service.py tests/modules/workflow/application/services/test_check_service.py
git commit -m "workflow: the fixer's gates: protected paths untouched and the fix committed" -m "Plan-Hash: $HASH"
```

---

## Self-review against the spec

| Spec section | Task |
|---|---|
| 1 inherited constraints: the run rows of design §3, all commands in order, first broken stops | Task 4 (`_findings`, `test_a_broken_checker_raises`, `test_findings_of_every_command_are_reported_in_order`) |
| 1 open point 1, worktree refusal texts | Tasks 4 and 5 |
| 1 open point 2, no command left is a `ValueError` | Task 4 (`no command`, `only blank commands`); none-like entries follow `plan_commands`, see note |
| 1 open point 3, `protected_entries` refuses absolute and `..` | Task 2 |
| 1 open point 4, fingerprint after the last command; sorted keys | Task 4 (`files.read == []` in the broken test; `list(...) == sorted(...)`) |
| 1 open point 5, cycle guard | Task 4 (`loop` link) |
| 1 open point 6, `"; "` join | Task 5 |
| 1 open point 7, no-fingerprint text | Task 5 |
| 1 open point 8, `findings.json` text, `ensure_ascii` | Task 4 (`test_a_finding_that_is_not_ascii_is_written_escaped`) |
| 2 files | File Structure; every file has a task |
| 3 `PROFILE_FILE`, `protected_entries`, `changed_paths` | Task 2 |
| 4.1 refusals in order, nothing run, logged or read | Task 4 (`runner.calls`, `logs.asked`, `files.read`, `files.asked` all empty) |
| 4.2 running, logs before judging, `CheckError` texts | Task 4 |
| 4.3 the answer and `findings.json` (also `[]`) | Task 4 |
| 4.4 the fingerprint over `Files` only | Task 4 (`test_the_fingerprint_...`, `test_a_protected_entry_spelled_with_dots_...`) |
| 5.1 `protected_untouched_gate` | Task 5 |
| 5.2 `fix_committed_gate`, `GitError` propagates | Task 5 |
| 6 `FakeFiles(links=...)` | Task 3 |
| 7 `CheckError` | Task 1 |
| 8.1-8.4 every named test, in the named file and tier | Tasks 1-5 (names copied verbatim; four extra tests split the attempt-folder and gate cases) |
| 9 review focus | Review Focus above, each line pinned to a test |
| 10 out of scope | Global Constraints; Task 5, Step 6 |

Note on spec 1 open point 2: the spec's parenthesis says "only blank or none-like entries", while section 4.1 step 3
and design §5.1 say `run` "plans as `verify` does", and `plan_commands` keeps a none-like card command (`"none"`) as a
command. This plan follows `plan_commands`: `["none"]` is run, and fails as `could not run none: ...` (a `CheckError`),
so it is never answered as clean either way.
<!-- task-pipeline: validated -->
