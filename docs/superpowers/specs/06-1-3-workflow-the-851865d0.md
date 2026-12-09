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
