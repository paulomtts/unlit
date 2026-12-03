# Card 03.4.1.6 — workflow: the integrate step

Card `6f22906b`, story S1 of milestone 4. Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (below **M4**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below **P3**), sections 5 to 7. The docs_commit cards
(`docs/superpowers/specs/03-4-1-4-workflow-docs-3429c885.md`, below **C4**, and
`docs/superpowers/specs/03-4-1-5-workflow-docs-9f7e3355.md`, below **C5**) are the model: same two-halves proof, same
replay shape, same map shape.

## 1. What this card delivers

All of `am`'s `src/agent_manager/steps/integrate.py` at `74cc2a0` (319 lines): `MergeInProgressError`, `merge_tip`,
`measure_merge`, `merge_completed_gate` and their helpers. `merge_tip` merges one story tip into the integration
branch's worktree with `--no-ff`, leaving any conflict in progress for a human or a resolver; `measure_merge` and
`merge_completed_gate` judge, from git alone, whether a merge the resolver says it finished really is finished.
It delivers:

- `MergeInProgressError` in `domain/errors.py`;
- two pure-rule files, `application/logic/integrate.py` (the merge's result) and `application/logic/merge_gate.py`
  (touched files, conflict markers, the verdict sentence);
- `WorktreeService.is_registered(repo_dir, worktree)`, a public answer to "does git have this worktree registered",
  so `merge_tip` uses the very test `ensure` uses (§4.3);
- two services: `IntegrateService` (`merge_tip`) and `MergeGateService` (`measure_merge`, `merge_completed_gate`);
- what each git command of the step does to a real repository, in the git tier;
- the replay of the 57 `integrate` cases of `tests/scenario/recordings/seams/steps.json`;
- two maps: `docs/project/engine-test-map/test_integrate_step.md` (the 39 tests of `am`'s `tests/steps/test_integrate.py`)
  and `docs/project/engine-test-map/steps_seam_integrate.md` (57 cases).

No deviation from `am` is decided (§4.7); `docs/project/engine-deviations.md` is not edited.

## 2. Inherited constraints

- Code comes over as it is; a move may reshape layout, never behaviour, except an obvious defect, which is fixed and
  written up (card text; P3 §5 l. 95-120; M4 §6 l. 123-125).
- Pure rules go to `application/logic/` or `domain/`; git and files behind a port; the sequence is a service (M4 §3
  l. 55-66). `uv run xarch where` before every new file; every path of §3 was checked.
- Git only through `GitPort` (M4 §3 l. 58-61), files only through `Files`. `GitPort`, `Files`, `FakeGitPort`,
  `FakeFiles`, `GitCli` are reused unchanged. No new port (M4 §3 l. 74-75: nothing to land).
- Services never call `Path.resolve`, `Path.absolute`, `os.getcwd` or `Path.is_file`/`read_bytes` directly: a touched
  file's path is `Path(worktree) / name`, asked through `Files.is_file` and read through `Files.read_bytes`.
- The engine speaks as `unlit` (P3 §5 l. 112-116): `integrate.py` writes no `am` word a person, agent or repository
  sees, so nothing is renamed. Messages are carried byte for byte.
- Tests in their folder's tier and that tier's shape; no private names; nothing skipped or xfailed; no wall clock (M4
  §6 l. 118-122, M4 §7 l. 128-131; `docs/project/testing.md`). The git tier may import only adapters and domain, so it
  runs `GitCli` alone (C4 §3, "Why the step is proved in two halves").
- One map row per `am` test; one seam row per case; a case not driven the same way is `left` with its reason, not
  forced (M4 §7 l. 133-136; card text).
- No `#` comments; docstrings state the contract only (no `am`, no history). `tests/scenario/` and the `am` pin are read,
  never edited. Never loosen the profile, a guard, a gate or an existing test.
- Test ids carry no comma (the map meta-test splits cells on commas).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, green on this card alone.

## 3. Placement

| What | Path | Part / tier |
|---|---|---|
| `MergeInProgressError` | `unlit/modules/workflow/domain/errors.py` (add) | domain; unit `tests/modules/workflow/domain/test_errors.py` (`E`, add) |
| `required_tip`, `merge_result`, `says_already_up_to_date`, `listed_lines`, `first_line` | `unlit/modules/workflow/application/logic/integrate.py` (new) | logic; unit `tests/modules/workflow/application/logic/test_integrate.py` (`U`, new) |
| `nul_separated`, `touched`, `has_conflict_markers`, `dirty_paths`, `merge_verdict` | `unlit/modules/workflow/application/logic/merge_gate.py` (new) | logic; unit `tests/modules/workflow/application/logic/test_merge_gate.py` (`UG`, new) |
| `WorktreeService.is_registered` | `unlit/modules/workflow/application/services/worktree_service.py` (edit) | services; `tests/modules/workflow/application/services/test_worktree_service.py` (`W`, add) |
| `IntegrateService` | `unlit/modules/workflow/application/services/integrate_service.py` (new) | services; integration `tests/modules/workflow/application/services/test_integrate_service.py` (`S`, new) |
| `MergeGateService` | `unlit/modules/workflow/application/services/merge_gate_service.py` (new) | services; integration `tests/modules/workflow/application/services/test_merge_gate_service.py` (`M`, new) |
| argv builders and git answers shared by `S`, `M`, `R` | `tests/modules/workflow/application/services/integrate_answers.py` (new) | integration support file |
| seam replay | `tests/modules/workflow/application/services/test_integrate_replay.py` (`R`, new) | integration |
| real-git commands | `tests/git/modules/workflow/adapters/test_git_cli_integrate.py` (`G`, new), `repos.py` (edit: add `make_tip`, `leave_a_conflict`) | git tier |

Why a new git-tier file: `test_git_cli.py` is already 765 lines; the integrate table is its own concern. Why two
services: `merge_tip` needs `WorktreeService`; the gate needs only git and files, and S5 binds the gate to the
integration worktree alone (M4 §2 l. 34, `am`'s `test_the_merge_gate_binds_the_integration_worktree_and_never_the_git_runner`).
Why two logic files: the profile's "one file per rule"; the merge's result and the gate's verdict are two rules.

Why two halves: `IntegrateService` and `MergeGateService` are services; no tier runs them on real git. `S` and `M` prove
the commands, their order, and how each answer is read; `G` proves what each command does to a real repository.
Milestone 5's whole-run replay runs them together.

## 4. Observable behaviour

### 4.1 `MergeInProgressError(worktree: str)` (domain)

A `RuntimeError`. `.worktree` is the text given. `str(error)` is exactly:
`a merge is already in progress in <worktree>: an earlier conflict was never resolved. A human must finish it -- resolve the conflict and commit in <worktree> -- then relaunch.`

### 4.2 Pure rules

`logic/integrate.py`:

- `required_tip(value: object) -> str` — `value` unchanged when it is a `str` whose stripped text is non-empty;
  otherwise `ValueError(f"merge_tip needs a non-empty tip ref, got {value!r}")`.
- `merge_result(*, created: bool, conflict: bool = False, files: Iterable[str] = (), merged: str | None = None,
  already_merged: bool = False, detail: str = "") -> dict[str, object]` — the keys `created`, `conflict`, `files` (a
  new `list`), `merged`, `already_merged`, `detail`, in that order, always all present.
- `says_already_up_to_date(output: str) -> bool` — whether `output`, lower-cased with `-` read as a space, contains
  `already up to date` (`Already up to date.` and `Already up-to-date.` both are).
- `listed_lines(output: str) -> list[str]` — each non-blank line of `output`, stripped, in order (reads
  `diff --name-only --diff-filter=U`).
- `first_line(text: str) -> str` — the first non-blank line, stripped, or `""`.

`logic/merge_gate.py`:

- `nul_separated(output: str) -> list[str]` — the non-empty fields of `output` split on `"\0"`, never unquoted.
- `touched(diffed: list[str], unmerged: list[str]) -> list[str]` — `diffed`, then each of `unmerged` not already in
  `diffed`, in order.
- `has_conflict_markers(content: bytes) -> bool` — `True` only when some line (`bytes.splitlines`, so `\r\n` counts)
  starts with `b"<<<<<<< "` and some line starts with `b">>>>>>> "`. `=======` alone never counts; a marker mid-line
  or without the trailing space never counts; content need not be UTF-8.
- `dirty_paths(status: str) -> list[str]` — each non-blank line of a porcelain status, stripped (so ` M b.js` reads
  `M b.js`; carried, §4.7).
- `merge_verdict(*, in_progress: bool, marked: list[str], dirty: list[str]) -> dict[str, str] | None` — `None` when all
  three are empty/false. Otherwise `{"detail": text}`, `text` the sentences joined by one space, in this order:
  1. `The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it.` when `in_progress`,
     else `The merge is not complete.`;
  2. `Conflict markers remain in: <marked joined by ", ">.` when `marked`;
  3. `The working tree is not clean: <dirty joined by "; ">.` when `dirty`.

### 4.3 `WorktreeService.is_registered(repo_dir: str, worktree: str) -> bool` (add)

Runs `["-C", repo_dir, "worktree", "list", "--porcelain"]` once and answers whether `worktree` is one of the listed
paths, either as text or as the same place by `Files.same_place` (the test `ensure` already uses: a trailing `/` or a
`/.` spelling counts). Its folder need not exist. A `GitError` propagates. No validation of its arguments (the
caller validated). `ensure`'s own behaviour and calls do not change; the existing `W` rows stay untouched.

### 4.4 `IntegrateService(git: GitPort, worktree: WorktreeService)` — `merge_tip`

`merge_tip(repo_dir: object, worktree: object, integration_branch: object, base_branch: object, tip: object) -> dict[str, object]`

1. Validates, in this order, before any git command: `required_tip(tip)`;
   `required_name(integration_branch, "integration_branch")`; `required_name(base_branch, "base_branch")`;
   `required_absolute(worktree, "worktree")`; `required_absolute(repo_dir, "repo_dir")` (the existing
   `logic/worktree.py` rules; messages `worktree.ensure needs a non-empty <field> name, got <repr>` and
   `worktree.ensure needs an absolute path for <field>, got <repr>`). A refusal runs no git.
2. Refuses an unfinished merge: `is_registered(repo, wt)`; when registered, runs
   `["-C", wt, "rev-parse", "--verify", "--quiet", "MERGE_HEAD"]`. Exit 1 (`GitError.exit_code == 1`) means none.
   Success raises `MergeInProgressError(wt)` and nothing after it runs. Any other `GitError` propagates. When not
   registered, no probe runs.
3. `ensured = worktree.ensure(integration_branch, base_branch, wt, repo)` (no fast-forward); `created` is
   `bool(ensured["created"])`.
4. `["-C", wt, "merge-base", "--is-ancestor", tip, "HEAD"]`: success returns
   `merge_result(created=created, merged=tip, already_merged=True)` and no merge runs; exit 1 continues; any other
   `GitError` (a bad ref is 128) propagates.
5. `["-C", wt, "merge", "--no-ff", "--no-edit", tip]`:
   - success whose output `says_already_up_to_date` → `merge_result(created=created, merged=tip, already_merged=True)`;
   - other success → `merge_result(created=created, merged=tip)`;
   - `GitError` → `["-C", wt, "diff", "--name-only", "--diff-filter=U"]`; when it lists files →
     `merge_result(created=created, conflict=True, files=<listed_lines>, detail=first_line(error.message))`, the merge
     left in progress; when it lists none, the merge's `GitError` propagates, that very object.

`tip` is reported exactly as given (a sha stays a sha). It never runs `reset`, `clean`, `commit`, `push`, `prune`,
`merge --abort`, `checkout -f`, `worktree remove`, `update-ref` or `branch`, and never names the base in a write.

### 4.5 `MergeGateService(git: GitPort, files: Files)`

`measure_merge(worktree: str | Path) -> dict[str, object]` — `wt = str(worktree)`, no validation (carried):

1. `in_progress`: `["-C", wt, "rev-parse", "--verify", "--quiet", "MERGE_HEAD"]`, success true, exit 1 false, else
   propagate.
2. `status`: `["-C", wt, "status", "--porcelain", "--untracked-files=all"]`, its output untouched.
3. touched files: while in progress, `touched(nul_separated(["-C", wt, "diff", "--name-only", "-z", "HEAD"]),
   nul_separated(["-C", wt, "diff", "--name-only", "-z", "--diff-filter=U"]))`; otherwise
   `["-C", wt, "rev-parse", "--verify", "--quiet", "HEAD^1"]` (exit 1: nothing touched, no diff runs; other failure
   propagates) then `nul_separated(["-C", wt, "diff", "--name-only", "-z", "HEAD^1", "HEAD"])`.
4. `marked_files`: each touched name, in order, for which `Files.is_file(Path(wt) / name)` and
   `has_conflict_markers(Files.read_bytes(Path(wt) / name))`. A name that is not a file is skipped and never read. An
   `OSError` reading propagates.

Returns `{"merge_in_progress", "status", "marked_files"}` in that order. Every command is `-C <wt>` and one of
`rev-parse`, `status`, `diff`.

`merge_completed_gate(result: object, worktree: str | Path) -> dict[str, str] | None` — `result` is accepted and never
read (a resolver's `resolved: true` changes nothing). Returns `merge_verdict(in_progress=..., marked=...,
dirty=dirty_paths(status))` over `measure_merge(worktree)`. Every `GitError` propagates: never a pass, never a verdict.

### 4.6 What the seam replay asserts

`R` replays three groups and names the fourth, with `test_every_recorded_integrate_case_is_mapped` holding the sets
exact (57 unique ids = `REFUSED` 8 ∪ `CALLED` 15 ∪ `REAL` 34, disjoint; every `REFUSED` case recorded
`all_git_calls == []`; every `CALLED` case recorded exactly one key in `git_calls`; `set(SCRIPTS) == CALLED`).

- `REFUSED` (the 8 `bad_arguments_raise_before_any_git_invocation_*`): `merge_tip` over an empty `FakeGitPort`
  answers the recorded `{"raised": {"attributes": {}, "message", "type": "ValueError"}}`, and `git.calls == []`.
- `CALLED` (15): the case's one recorded call (the index in `git_calls`) is run on `/case` with git's answers scripted
  by hand (`SCRIPTS[case.id]` in `integrate_answers.py`: the argv answers, the files `FakeFiles` holds, the folders
  that exist); the answer equals `case.returned[index]` and `git.calls` equals `git_calls[index]`, both with `<case>`
  expanded. Ids:
  `an_existing_branch_and_worktree_are_reused`, `a_removed_worktree_is_re_added_on_the_existing_branch_without_b`,
  `an_already_merged_tip_never_reaches_git_merge`, `a_conflict_is_reported_and_left_in_progress`,
  `a_worktree_not_yet_registered_skips_the_probe`, `measure_merge_reports_a_merge_left_in_progress`,
  `measure_merge_reports_a_finished_merge`, `the_gate_passes_a_finished_merge`,
  `the_gate_fails_a_merge_still_in_progress`, `the_gate_fails_a_finished_merge_with_a_dirty_tree_untracked`,
  `the_gate_fails_a_finished_merge_with_a_dirty_tree_modified`,
  `the_gate_fails_a_committed_resolution_that_kept_the_markers`, `the_gate_passes_a_touched_file_with_only_an_underline`,
  `a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge`,
  `the_gate_ignores_markers_in_a_file_the_merge_did_not_touch` (each prefixed `integrate.`).
  `merge_tip` cases run through `IntegrateService(git, WorktreeService(git, files, FakeRepositoryLock(), StaleBaseService(...)))`
  built as `test_worktree_replay.py` builds it; gate and measure cases through `MergeGateService(git, files)`.
- `REAL` (the other 34, `no_forbidden_git_operation_runs_on_any_path` among them): `left` in the map, each pointing at
  the `S`/`M`/`U`/`UG`/`G` tests that prove it (Finding 1 of the seam map).

A `CALLED` replay that does not match means `unlit` differs from the recording: fix the code, never the case. If a
difference is decided to be a deviation, stop: none is expected (§4.7).

### 4.7 Deviations considered and not taken

- `dirty_paths` strips each porcelain line, so ` M b.js` and `M  b.js` read alike in the verdict. The recording pins
  `M b.js` (`the_gate_fails_a_finished_merge_with_a_dirty_tree_modified`); the verdict is a sentence for a resolver,
  not a parse. Carried; a Finding closed by "Milestone 5, the maintainer's call".
- `merge_completed_gate`'s unused `result`: kept, the declared workflow binds it; the docstring says it is never read.
- `measure_merge` accepts a relative `worktree` (`merge_tip` does not): carried, no caller passes one.

## 5. Tests

Every table row is a `pytest.param` with an `id` (no commas). Every `S` and `M` row asserts the exact `git.calls`
list, and every `S` row also that no argv contains a forbidden verb (§4.4's list, as argv tokens: `reset`, `clean`,
`commit`, `push`, `prune`, `--abort`, `-f` after `checkout`, `remove` after `worktree`, `update-ref`, `branch`).

### 5.1 Unit — `E` (add to `tests/modules/workflow/domain/test_errors.py`)

- `test_merge_in_progress_error_names_the_worktree_and_who_must_finish_it`: exact message, `.worktree`, is a
  `RuntimeError`.

### 5.2 Unit — `U` `tests/modules/workflow/application/logic/test_integrate.py` (new)

- `test_required_tip` — ids `a ref is returned as given`, `a sha is returned as given`, `empty`, `blank`, `none`,
  `a number` (the last four raise the exact message).
- `test_merge_result_has_every_key_in_order_with_defaults`.
- `test_says_already_up_to_date` — `Already up to date.`, `Already up-to-date.`, upper case, `Merge made by the 'ort'
  strategy.` (false), empty (false).
- `test_listed_lines` — blank lines and surrounding space dropped, order kept.
- `test_first_line` — leading blank lines skipped; all blank gives `""`.

### 5.3 Unit — `UG` `tests/modules/workflow/application/logic/test_merge_gate.py` (new)

- `test_has_conflict_markers` — the seven `am` bodies with ids `both markers`, `both markers crlf`,
  `markdown underline only`, `opening only`, `closing only`, `markers mid line`, `markers without the space`, plus
  `binary bytes around both markers` (non-UTF-8 bytes, true).
- `test_nul_separated` — names with a space, `é`, a double quote; empty fields dropped.
- `test_touched` — unmerged names already diffed are not repeated; new ones follow in order.
- `test_dirty_paths` — `?? scratch.txt`, ` M b.js` reads `M b.js`, `UU a.js`, blank lines dropped.
- `test_merge_verdict` — ids `nothing wrong passes`, `in progress alone`, `markers alone`, `dirty alone`,
  `every failure in order` (exact `detail` strings of §4.2; no newline in any).

### 5.4 Integration — `W` (add to `test_worktree_service.py`)

- `test_is_registered` — ids `listed as given`, `listed with a trailing slash`, `listed spelled with a dot segment`,
  `not listed`, `listed but its folder is gone` (true); asserts the one `worktree list` call.
- `test_is_registered_propagates_a_failing_worktree_list`.

### 5.5 Integration — `S` `test_integrate_service.py` (new)

- `test_bad_arguments_raise_before_any_git_runs` — the 8 `am` ids (`empty tip`, `blank tip`, `none tip`,
  `empty integration branch`, `none integration branch`, `blank base branch`, `relative worktree`,
  `relative repo dir`), exact messages, `git.calls == []`.
- `test_merge_tip` (table: script, files/folders, args, expected return or raised type+message, expected calls) — ids:
  `a fresh worktree is cut from the local base when there is no origin`,
  `a fresh worktree is cut from origin base when origin resolves`,
  `a clean merge reports what was merged`,
  `an existing worktree is reused after a MERGE_HEAD probe answering none`,
  `a removed worktree is re-added on the existing branch without -b`,
  `a tip given as a sha is merged and reported as given`,
  `an already merged tip returns the no-op and never runs merge`,
  `git saying already up to date is also the no-op`,
  `git saying already up-to-date is also the no-op`,
  `a conflict is reported with its files and first line and left in progress`,
  `a conflict across several files lists them all in git's order`,
  `a bad tip ref raises the ancestry probe's error`,
  `a merge refused with no unmerged file raises the merge's error`,
  `a merge in progress refuses before ensure runs`,
  `a differently spelled worktree path is still refused mid-merge`,
  `a MERGE_HEAD probe failing otherwise propagates`,
  `a worktree not yet registered skips the MERGE_HEAD probe`,
  `a conflict a human resolved and committed is the no-op on relaunch`,
  `a failing worktree list propagates before anything else`.
  A raised `GitError` is asserted to be the scripted object (`is`).
- `test_a_merge_a_no_op_a_conflict_and_a_refusal_run_no_forbidden_verb` — one `FakeGitPort` with list answers, the
  four calls of `am`'s `test_no_forbidden_git_operation_runs_on_any_path` in order; asserts each return/raise and the
  whole call list free of forbidden verbs and of any argv writing `main`.

### 5.6 Integration — `M` `test_merge_gate_service.py` (new)

- `test_measure_merge` — ids: `a merge left in progress reports MERGE_HEAD its status and the marked file`,
  `a finished merge reports nothing`, `a touched file holding both markers is marked`,
  `markers in a file the merge did not touch are ignored`, `an unusual name is read by its real name`
  (one row per `my notes.md`, `café.md`, `say "hi".md` — three rows), `a touched binary file is scanned as bytes`,
  `a touched file that was deleted is skipped and never read`, `a head with no parent touched nothing`,
  `an unmerged path missing from the diff is still read`. Asserts the return and the calls; for skipped/untouched names,
  that `FakeFiles` was never asked to read them.
- `test_merge_completed_gate` — ids: `a finished merge passes`, `a merge still in progress fails`,
  `an untracked file fails a finished merge`, `a modified file fails a finished merge`,
  `a committed resolution that kept the markers fails`, `a touched file with only an underline passes`,
  `a resolver claiming resolved does not pass an unfinished merge`, `markers in an untouched file are ignored`,
  `every failure is named in order`. Exact `detail` text, as recorded where a case exists.
- `test_a_git_failure_propagates_from_the_gate` — ids `MERGE_HEAD probe exit 128`, `status exit 1`, `diff exit 1`,
  `first parent probe exit 128`, `not a repository`; the scripted object is raised (`is`) and no call follows it.
- `test_the_gate_asks_git_only_read_only_questions_about_the_worktree` — over the calls of every
  `test_merge_completed_gate` row: `argv[:2] == ["-C", wt]`, `argv[2]` in `rev-parse`/`status`/`diff`.

### 5.7 Git tier — `G` `tests/git/modules/workflow/adapters/test_git_cli_integrate.py` (new)

One table `test_what_each_integrate_command_does_to_a_repository(arrange, argv, failure, observe, holds)` in
`test_git_cli.py`'s `DOCS_COMMIT_COMMANDS` shape (`GitCli().run`, arranged with `repos.py`'s `init_repo`, `commit`,
`git`, `identify`, and the new `make_tip(repo, tmp, branch, files) -> str` and `leave_a_conflict(repo, wt, tmp) -> str`).
Every row also asserts the base `main` did not move. Ids:

- `merge no-ff no-edit of a story makes a two-parent commit with git's message`;
- `merge of a conflicting tip exits 1 and leaves MERGE_HEAD and both markers`;
- `the conflicting merge's stdout starts with Auto-merging`;
- `merge of a tip already contained prints Already up to date`;
- `merge refused by a local edit exits non-zero and leaves no MERGE_HEAD and the edit`;
- `merge-base is-ancestor of a merged tip succeeds`, `... of an unmerged tip exits 1`, `... of a bad ref exits 128`;
- `diff name-only diff-filter U lists the unmerged files in order`;
- `rev-parse verify quiet MERGE_HEAD exits 1 with no merge`, `... prints the tip mid-merge`;
- `rev-parse verify quiet HEAD^1 on a root commit exits 1`;
- `diff name-only -z HEAD lists the touched names unquoted` (space, `é`, quote);
- `diff name-only -z HEAD^1 HEAD after a merge lists the tip's files including a deleted one`;
- `status porcelain untracked-files all lists an untracked and a modified file`;
- `rev-parse in a missing folder exits 128`;
- `worktree list porcelain stops listing a removed worktree`.

### 5.8 Seam replay — `R` `test_integrate_replay.py` (new)

`test_every_recorded_integrate_case_is_mapped`, `test_a_refused_case_answers_what_am_recorded` (8),
`test_a_called_case_runs_the_calls_am_recorded` (15), as §4.6; built on `tests/modules/workflow/steps_recording.py`'s
`CASES`, `cases`, `expand` and shaped like `test_docs_commit_replay.py`.

## 6. The maps

### 6.1 `docs/project/engine-test-map/test_integrate_step.md` (new)

The basename `test_integrate.md` is taken: it maps `am`'s `tests/workflow/test_integrate.py` (the declared workflow,
card S5). **Call:** this card's map is `test_integrate_step.md`; its `Source:` line names
`tests/steps/test_integrate.py`. Add one sentence under `test_integrate.md`'s `Source:` line pointing to it, and one to
the README's **Layout** bullet: "Two `am` files named `test_integrate.py` exist; `tests/steps/test_integrate.py` is
`test_integrate_step.md`." `test_integrate.md`'s rows stay as they are.

Sections as `test_docs_commit.md`: `Source:` (card `6f22906b`), `## Findings`, `## Where each name went` (every `am`
name and test helper to its `unlit` place), `## Tests` with abbreviations `E`, `U`, `UG`, `W`, `S`, `M`, `G`, `R`
defined as `` `X` is `tests/...py` ``, and 39 rows, one per `am` test function (line numbers as in `am`). No row is
`left`. Findings:

1. The step is proved in two halves, never on real git end to end (as C4's Finding 1). Milestone 5.
2. `dirty_paths` strips each porcelain line, so a staged and an unstaged modification read alike in the verdict;
   carried as recorded. Milestone 5, the maintainer's call.
3. A touched file that cannot be read (permissions) raises its `OSError` out of `measure_merge` and the gate, as in
   `am`; no test pins it. Milestone 5, the maintainer's call.

### 6.2 `docs/project/engine-test-map/steps_seam_integrate.md` (new)

As `steps_seam_docs_commit.md`: `Source:` (card `6f22906b`, the recording, its 57 `integrate` cases, link to
`test_integrate_step.md`); the replay conventions (`/case`, raised calls asserted by class name and whole message);
`## Findings` with 1. **The real-repository cases are not replayed** (they record repository state, not every git
call; forced-answer runners and multi-call sequences are proved by the rows named). Milestone 5.; `## Tests` with
`Abbreviations: as in [test_integrate_step.md](test_integrate_step.md#tests).`, the guard sentence, and one row per
case: 23 `replayed` (naming `R::test_a_refused_case_answers_what_am_recorded[<id>]` or
`R::test_a_called_case_runs_the_calls_am_recorded[<id>]`), 34 `left` ("real repositories (Finding 1); proved by the
tests named", naming them).

## 7. Out of scope

- The declared `INTEGRATE` workflow, binding `merge_completed_gate` as a gate, and `am`'s `tests/workflow/test_integrate.py`
  and `tests/test_integrate_workflow.py` (S5 and S6 cards).
- The controller use case "run the integrate workflow" (S6).
- `integration.py` and `bases.py` (milestone 5, `runs`).
- Any change to `ensure`'s behaviour, `GitPort`, `Files`, `GitCli` or the fakes.
- The milestone-4 section of the map README (S7).

## 8. Risks for the planner

- `required_absolute` strips; `merge_tip` passes the stripped `wt` to `is_registered`, `ensure`, and every `-C`.
- In `S`, scripts must match `WorktreeService.ensure`'s real call order (for-each-ref, worktree list, origin probe,
  under the lock a second list and `worktree add`, then `rev-list --count`); `worktree_answers.py`'s builders give
  them. `FakeRepositoryLock` journals lock events; assert them only where `ensure` locks.
- In `R`, recorded `<sha:N>` placeholders do not appear in the 15 `CALLED` calls or returns; if one does, substitute it
  as `test_docs_commit_replay.py` does.
- The `M` touched-name rows put the file at `Path(wt) / name` in `FakeFiles`; a name with a `"` is a valid path.
