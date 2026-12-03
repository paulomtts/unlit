# Card 03.4.1.6 — workflow: the integrate step Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `steps/integrate.py` over whole: `merge_tip` merges one story tip into the integration branch's
worktree with `--no-ff`, leaving a conflict in progress, and `measure_merge` / `merge_completed_gate` judge from git
alone whether a merge is finished.

**Architecture:** `MergeInProgressError` joins `domain/errors.py`. Two pure-rule files, `application/logic/integrate.py`
(the merge's result) and `application/logic/merge_gate.py` (touched files, conflict markers, the verdict). `WorktreeService`
gains a public `is_registered(repo_dir, worktree)`. Two services: `IntegrateService(git, worktree: WorktreeService)`
with `merge_tip`, and `MergeGateService(git, files)` with `measure_merge` and `merge_completed_gate`. The services are
proved over `FakeGitPort` / `FakeFiles` (integration tier) and replayed against the steps' seam recording; what each git
command does is proved on real git in the git tier. Two maps record where every `am` test and recorded case went.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`; git through `GitPort` only, files through `Files` only.

**Spec:** `docs/superpowers/specs/03-4-1-6-workflow-the-6f22906b.md` (prepended below, under **The spec**). Parent
designs: `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md`,
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`; the model cards
`docs/superpowers/specs/03-4-1-4-workflow-docs-3429c885.md` and `docs/superpowers/specs/03-4-1-5-workflow-docs-9f7e3355.md`.
The `am` source is `/home/mtts/Code/agent-manager-pin/src/agent_manager/steps/integrate.py` and its tests
`/home/mtts/Code/agent-manager-pin/tests/steps/test_integrate.py` (read, never edit).

## Global Constraints

- Gates, green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only (what a caller can rely on): no history, no implementation, no `am`.
- `tests/scenario/` and the `am` pin (`/home/mtts/Code/agent-manager-pin`, commit `74cc2a0`) are read, never edited.
- Never loosen the profile, a guard, a gate or an existing test; the existing `W` rows of `test_worktree_service.py`
  stay untouched; `ensure`'s behaviour and calls do not change.
- Git only through `GitPort`, files only through `Files`; `GitPort`, `Files`, `FakeGitPort`, `FakeFiles`, `GitCli` are
  reused unchanged; no new port. Services never call `Path.resolve`, `Path.absolute`, `os.getcwd`, `Path.is_file` or
  `Path.read_bytes` directly: a touched file is `Path(worktree) / name`, asked through `Files.is_file` and read through
  `Files.read_bytes`.
- Messages are carried byte for byte (§4.1, §4.2, §4.4); nothing is renamed; no deviation is taken, and
  `docs/project/engine-deviations.md` is not edited.
- Tests in their folder's tier and that tier's shape; no private names imported; nothing skipped or xfailed; no wall
  clock. The git tier imports only adapters, domain and `tests/git/`.
- Every table row is a `pytest.param` with an `id`; **test ids carry no comma** (the map meta-test splits cells on
  commas).
- One map row per `am` test function (39), one seam row per recorded case (57).
- Run `uv run xarch where <path>` before creating a file (every new path of this plan was checked).
- Never run a process-killing command by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

Inputs the spec implies but no test it lists exercises, most likely to bite first. Each has its test in the owning task.

1. **`merge_tip` given `Path` objects** for `worktree` and `repo_dir` (the engine's context holds `Path`s): the text
   reaches git exactly as for a `str`. Task 4, `S::test_merge_tip[paths given as path objects reach git as text]`.
2. **Padded paths** (`"  /abs/wt "`): `required_absolute` strips, and the stripped text must reach
   `is_registered`, `ensure` and every `-C`, never the padded one. Task 4,
   `S::test_merge_tip[padded paths reach every git command stripped]`.
3. **git that cannot start** (`GitError.exit_code is None`) on a probe whose exit 1 means "no": it must propagate,
   never read as "no merge in progress". Task 4, `S::test_merge_tip[git that cannot start is never read as no merge in
   progress]`; Task 5, `M::test_a_git_failure_propagates_from_the_gate[git that cannot start]`.
4. **A touched name that is a folder** (a directory or submodule path in the diff): skipped, never read, never an
   `IsADirectoryError`. Task 5, `M::test_measure_merge[a touched name that is a folder is skipped and never read]`.
5. **`measure_merge` given a `Path`** (as the workflow binds it): the same commands, `-C` with its text. Task 5,
   `M::test_measure_merge_reads_a_worktree_given_as_a_path_as_text`.

### Choices this plan makes inside the spec

- `test_required_tip` is one table over all six ids; a refusal is caught and compared by type and whole message.
- `M`'s three unusual-name rows are `an unusual name is read by its real name with a space` / `with an accent` /
  `with a double quote` (the names themselves, `café.md` and `say "hi".md`, would make pytest escape the id).
- `W::test_is_registered` carries a `folders` column, so `listed but its folder is gone` really has no folder.
- `S` checks every argv of every row: no forbidden verb (`reset`, `clean`, `commit`, `push`, `prune`, `--abort`,
  `update-ref`, `branch`, `-f` with `checkout`, `remove` with `worktree`), and no write verb (`merge`, `update-ref`,
  `push`, `reset`, `commit`, `branch`, `checkout`) naming `main` or `*/main`.
- `test_integrate.md` gains its pointer sentence at the end of its `Source:` paragraph; the README's **Layout** bullet
  gains the sentence the spec gives.

### Validation

Every code block of Tasks 1-8 was applied to a scratch copy of this repository at `eac5a89` and run there:
`uv run pytest -q` (8552 passed), `uv run ruff check` clean,
`uv run xarch check --strict` clean, the 15 `CALLED` replays matching the recording, and all 17 git-tier rows passing
on git 2.56.1.

---

## The spec

The spec `docs/superpowers/specs/03-4-1-6-workflow-the-6f22906b.md`, verbatim below its marker (headings demoted three
levels); the workflow commits both files together. Its sections map to tasks: §4.1, §4.2 (`logic/integrate.py`), §5.1,
§5.2 → Task 1; §4.2 (`logic/merge_gate.py`), §5.3 → Task 2; §4.3, §5.4 → Task 3; §4.4, §5.5 → Task 4; §4.5, §5.6 →
Task 5; §4.6, §5.8 → Task 6; §5.7 → Task 7; §6 → Task 8.

<!-- spec begins -->

#### Card 03.4.1.6 — workflow: the integrate step

Card `6f22906b`, story S1 of milestone 4. Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (below **M4**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below **P3**), sections 5 to 7. The docs_commit cards
(`docs/superpowers/specs/03-4-1-4-workflow-docs-3429c885.md`, below **C4**, and
`docs/superpowers/specs/03-4-1-5-workflow-docs-9f7e3355.md`, below **C5**) are the model: same two-halves proof, same
replay shape, same map shape.

##### 1. What this card delivers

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

##### 2. Inherited constraints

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

##### 3. Placement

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

##### 4. Observable behaviour

###### 4.1 `MergeInProgressError(worktree: str)` (domain)

A `RuntimeError`. `.worktree` is the text given. `str(error)` is exactly:
`a merge is already in progress in <worktree>: an earlier conflict was never resolved. A human must finish it -- resolve the conflict and commit in <worktree> -- then relaunch.`

###### 4.2 Pure rules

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

###### 4.3 `WorktreeService.is_registered(repo_dir: str, worktree: str) -> bool` (add)

Runs `["-C", repo_dir, "worktree", "list", "--porcelain"]` once and answers whether `worktree` is one of the listed
paths, either as text or as the same place by `Files.same_place` (the test `ensure` already uses: a trailing `/` or a
`/.` spelling counts). Its folder need not exist. A `GitError` propagates. No validation of its arguments (the
caller validated). `ensure`'s own behaviour and calls do not change; the existing `W` rows stay untouched.

###### 4.4 `IntegrateService(git: GitPort, worktree: WorktreeService)` — `merge_tip`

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

###### 4.5 `MergeGateService(git: GitPort, files: Files)`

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

###### 4.6 What the seam replay asserts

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

###### 4.7 Deviations considered and not taken

- `dirty_paths` strips each porcelain line, so ` M b.js` and `M  b.js` read alike in the verdict. The recording pins
  `M b.js` (`the_gate_fails_a_finished_merge_with_a_dirty_tree_modified`); the verdict is a sentence for a resolver,
  not a parse. Carried; a Finding closed by "Milestone 5, the maintainer's call".
- `merge_completed_gate`'s unused `result`: kept, the declared workflow binds it; the docstring says it is never read.
- `measure_merge` accepts a relative `worktree` (`merge_tip` does not): carried, no caller passes one.

##### 5. Tests

Every table row is a `pytest.param` with an `id` (no commas). Every `S` and `M` row asserts the exact `git.calls`
list, and every `S` row also that no argv contains a forbidden verb (§4.4's list, as argv tokens: `reset`, `clean`,
`commit`, `push`, `prune`, `--abort`, `-f` after `checkout`, `remove` after `worktree`, `update-ref`, `branch`).

###### 5.1 Unit — `E` (add to `tests/modules/workflow/domain/test_errors.py`)

- `test_merge_in_progress_error_names_the_worktree_and_who_must_finish_it`: exact message, `.worktree`, is a
  `RuntimeError`.

###### 5.2 Unit — `U` `tests/modules/workflow/application/logic/test_integrate.py` (new)

- `test_required_tip` — ids `a ref is returned as given`, `a sha is returned as given`, `empty`, `blank`, `none`,
  `a number` (the last four raise the exact message).
- `test_merge_result_has_every_key_in_order_with_defaults`.
- `test_says_already_up_to_date` — `Already up to date.`, `Already up-to-date.`, upper case, `Merge made by the 'ort'
  strategy.` (false), empty (false).
- `test_listed_lines` — blank lines and surrounding space dropped, order kept.
- `test_first_line` — leading blank lines skipped; all blank gives `""`.

###### 5.3 Unit — `UG` `tests/modules/workflow/application/logic/test_merge_gate.py` (new)

- `test_has_conflict_markers` — the seven `am` bodies with ids `both markers`, `both markers crlf`,
  `markdown underline only`, `opening only`, `closing only`, `markers mid line`, `markers without the space`, plus
  `binary bytes around both markers` (non-UTF-8 bytes, true).
- `test_nul_separated` — names with a space, `é`, a double quote; empty fields dropped.
- `test_touched` — unmerged names already diffed are not repeated; new ones follow in order.
- `test_dirty_paths` — `?? scratch.txt`, ` M b.js` reads `M b.js`, `UU a.js`, blank lines dropped.
- `test_merge_verdict` — ids `nothing wrong passes`, `in progress alone`, `markers alone`, `dirty alone`,
  `every failure in order` (exact `detail` strings of §4.2; no newline in any).

###### 5.4 Integration — `W` (add to `test_worktree_service.py`)

- `test_is_registered` — ids `listed as given`, `listed with a trailing slash`, `listed spelled with a dot segment`,
  `not listed`, `listed but its folder is gone` (true); asserts the one `worktree list` call.
- `test_is_registered_propagates_a_failing_worktree_list`.

###### 5.5 Integration — `S` `test_integrate_service.py` (new)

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

###### 5.6 Integration — `M` `test_merge_gate_service.py` (new)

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

###### 5.7 Git tier — `G` `tests/git/modules/workflow/adapters/test_git_cli_integrate.py` (new)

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

###### 5.8 Seam replay — `R` `test_integrate_replay.py` (new)

`test_every_recorded_integrate_case_is_mapped`, `test_a_refused_case_answers_what_am_recorded` (8),
`test_a_called_case_runs_the_calls_am_recorded` (15), as §4.6; built on `tests/modules/workflow/steps_recording.py`'s
`CASES`, `cases`, `expand` and shaped like `test_docs_commit_replay.py`.

##### 6. The maps

###### 6.1 `docs/project/engine-test-map/test_integrate_step.md` (new)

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

###### 6.2 `docs/project/engine-test-map/steps_seam_integrate.md` (new)

As `steps_seam_docs_commit.md`: `Source:` (card `6f22906b`, the recording, its 57 `integrate` cases, link to
`test_integrate_step.md`); the replay conventions (`/case`, raised calls asserted by class name and whole message);
`## Findings` with 1. **The real-repository cases are not replayed** (they record repository state, not every git
call; forced-answer runners and multi-call sequences are proved by the rows named). Milestone 5.; `## Tests` with
`Abbreviations: as in [test_integrate_step.md](test_integrate_step.md#tests).`, the guard sentence, and one row per
case: 23 `replayed` (naming `R::test_a_refused_case_answers_what_am_recorded[<id>]` or
`R::test_a_called_case_runs_the_calls_am_recorded[<id>]`), 34 `left` ("real repositories (Finding 1); proved by the
tests named", naming them).

##### 7. Out of scope

- The declared `INTEGRATE` workflow, binding `merge_completed_gate` as a gate, and `am`'s `tests/workflow/test_integrate.py`
  and `tests/test_integrate_workflow.py` (S5 and S6 cards).
- The controller use case "run the integrate workflow" (S6).
- `integration.py` and `bases.py` (milestone 5, `runs`).
- Any change to `ensure`'s behaviour, `GitPort`, `Files`, `GitCli` or the fakes.
- The milestone-4 section of the map README (S7).

##### 8. Risks for the planner

- `required_absolute` strips; `merge_tip` passes the stripped `wt` to `is_registered`, `ensure`, and every `-C`.
- In `S`, scripts must match `WorktreeService.ensure`'s real call order (for-each-ref, worktree list, origin probe,
  under the lock a second list and `worktree add`, then `rev-list --count`); `worktree_answers.py`'s builders give
  them. `FakeRepositoryLock` journals lock events; assert them only where `ensure` locks.
- In `R`, recorded `<sha:N>` placeholders do not appear in the 15 `CALLED` calls or returns; if one does, substitute it
  as `test_docs_commit_replay.py` does.
- The `M` touched-name rows put the file at `Path(wt) / name` in `FakeFiles`; a name with a `"` is a valid path.


<!-- spec ends -->

## File structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/workflow/domain/errors.py` | modify (append) | `MergeInProgressError` |
| `unlit/modules/workflow/application/logic/integrate.py` | create | the merge's rules: required tip, result, "already up to date", listed lines, first line |
| `unlit/modules/workflow/application/logic/merge_gate.py` | create | the gate's rules: NUL fields, touched names, conflict markers, dirty paths, verdict |
| `unlit/modules/workflow/application/services/worktree_service.py` | modify (one method) | `is_registered(repo_dir, worktree)` |
| `unlit/modules/workflow/application/services/integrate_service.py` | create | `IntegrateService.merge_tip` |
| `unlit/modules/workflow/application/services/merge_gate_service.py` | create | `MergeGateService.measure_merge`, `.merge_completed_gate` |
| `tests/modules/workflow/domain/test_errors.py` | modify (append) | `E` |
| `tests/modules/workflow/application/logic/test_integrate.py` | create | `U` |
| `tests/modules/workflow/application/logic/test_merge_gate.py` | create | `UG` |
| `tests/modules/workflow/application/services/test_worktree_service.py` | modify (append) | `W` |
| `tests/modules/workflow/application/services/integrate_answers.py` | create (Task 4), append (Task 5) | argv builders, git answers and call lists shared by `S`, `M`, `R` |
| `tests/modules/workflow/application/services/test_integrate_service.py` | create | `S` |
| `tests/modules/workflow/application/services/test_merge_gate_service.py` | create | `M` |
| `tests/modules/workflow/application/services/test_integrate_replay.py` | create | `R` |
| `tests/git/modules/workflow/adapters/repos.py` | modify (imports, append) | `make_tip`, `leave_a_conflict` |
| `tests/git/modules/workflow/adapters/test_git_cli_integrate.py` | create | `G` |
| `docs/project/engine-test-map/test_integrate_step.md` | create | map of `am`'s 39 tests |
| `docs/project/engine-test-map/steps_seam_integrate.md` | create | map of the 57 recorded cases |
| `docs/project/engine-test-map/test_integrate.md` | modify (one sentence) | pointer to `test_integrate_step.md` |
| `docs/project/engine-test-map/README.md` | modify (one sentence) | the two `test_integrate.py` files |

---

### Task 1: `MergeInProgressError` and the merge's rules

**Files:**
- Modify: `unlit/modules/workflow/domain/errors.py` (append at the end)
- Create: `unlit/modules/workflow/application/logic/integrate.py`
- Modify: `tests/modules/workflow/domain/test_errors.py` (import list, append one test)
- Create: `tests/modules/workflow/application/logic/test_integrate.py`

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `MergeInProgressError(worktree: str)` — a `RuntimeError`, `.worktree`, `str()` as §4.1.
  - `required_tip(value: object) -> str`
  - `merge_result(*, created: bool, conflict: bool = False, files: Iterable[str] = (), merged: str | None = None,
    already_merged: bool = False, detail: str = "") -> dict[str, object]`
  - `says_already_up_to_date(output: str) -> bool`
  - `listed_lines(output: str) -> list[str]`
  - `first_line(text: str) -> str`

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/domain/test_errors.py`, add `MergeInProgressError` to the import list (alphabetical, after
`LimitWaitInterrupted`):

```python
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    GitError,
    LimitWaitInterrupted,
    MergeInProgressError,
    PartlyIgnoredDocumentsError,
    RepositoryLockTimeoutError,
    RoleBundleError,
    UntaggedDocumentsError,
    WorkflowError,
)
```

and append at the end of the file (two blank lines before it):

```python
def test_merge_in_progress_error_names_the_worktree_and_who_must_finish_it():
    error = MergeInProgressError("/abs/wt")

    assert error.worktree == "/abs/wt"
    assert str(error) == (
        "a merge is already in progress in /abs/wt: an earlier conflict was never resolved. A human must finish it -- "
        "resolve the conflict and commit in /abs/wt -- then relaunch."
    )
    assert isinstance(error, RuntimeError)
```

Create `tests/modules/workflow/application/logic/test_integrate.py`:

```python
import pytest

from unlit.modules.workflow.application.logic.integrate import (
    first_line,
    listed_lines,
    merge_result,
    required_tip,
    says_already_up_to_date,
)

SHA = "0123456789abcdef0123456789abcdef01234567"


@pytest.mark.parametrize("value, expected", [
    pytest.param("m5/story-a", "m5/story-a", id="a ref is returned as given"),
    pytest.param(SHA, SHA, id="a sha is returned as given"),
    pytest.param("", ValueError("merge_tip needs a non-empty tip ref, got ''"), id="empty"),
    pytest.param("   ", ValueError("merge_tip needs a non-empty tip ref, got '   '"), id="blank"),
    pytest.param(None, ValueError("merge_tip needs a non-empty tip ref, got None"), id="none"),
    pytest.param(7, ValueError("merge_tip needs a non-empty tip ref, got 7"), id="a number"),
])
def test_required_tip(value, expected):
    try:
        outcome: object = required_tip(value)
    except ValueError as error:
        outcome = error

    if isinstance(expected, ValueError):
        assert (type(outcome), str(outcome)) == (ValueError, str(expected))
    else:
        assert outcome is value


def test_merge_result_has_every_key_in_order_with_defaults():
    files = ("a.js", "b.js")

    plain = merge_result(created=True)
    full = merge_result(created=False, conflict=True, files=files, merged="m5/story-a", already_merged=True, detail="why")

    assert list(plain.items()) == [("created", True), ("conflict", False), ("files", []), ("merged", None),
                                   ("already_merged", False), ("detail", "")]
    assert list(full.items()) == [("created", False), ("conflict", True), ("files", ["a.js", "b.js"]),
                                  ("merged", "m5/story-a"), ("already_merged", True), ("detail", "why")]
    assert type(full["files"]) is list


@pytest.mark.parametrize("output, says", [
    pytest.param("Already up to date.\n", True, id="already up to date"),
    pytest.param("Already up-to-date.\n", True, id="already up-to-date"),
    pytest.param("ALREADY UP TO DATE\n", True, id="upper case"),
    pytest.param("Merge made by the 'ort' strategy.\n a.js | 2 +-\n", False, id="a real merge"),
    pytest.param("", False, id="empty"),
])
def test_says_already_up_to_date(output, says):
    assert says_already_up_to_date(output) is says


@pytest.mark.parametrize("output, lines", [
    pytest.param("a.js\nb.js\n", ["a.js", "b.js"], id="one name per line in order"),
    pytest.param("\n  b.js  \n\n a.js\n\n", ["b.js", "a.js"], id="blank lines and surrounding space are dropped"),
    pytest.param("", [], id="empty"),
])
def test_listed_lines(output, lines):
    assert listed_lines(output) == lines


@pytest.mark.parametrize("text, line", [
    pytest.param("Auto-merging a.js\nCONFLICT (content): Merge conflict in a.js\n", "Auto-merging a.js", id="the first line"),
    pytest.param("\n   \n  Auto-merging a.js  \nmore\n", "Auto-merging a.js", id="leading blank lines are skipped"),
    pytest.param("\n  \n", "", id="all blank"),
])
def test_first_line(text, line):
    assert first_line(text) == line
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/domain/test_errors.py tests/modules/workflow/application/logic/test_integrate.py`
Expected: FAIL — two collection errors: `ImportError: cannot import name 'MergeInProgressError'` and
`ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.integrate'`.

- [ ] **Step 3: Write the implementation**

Append to `unlit/modules/workflow/domain/errors.py` (two blank lines before it):

```python
class MergeInProgressError(RuntimeError):
    """A merge is already under way in the integration worktree, so no new merge starts on top of it.

    `worktree` is the path as given; `str()` names it twice and says a human must resolve the conflict and commit there,
    then relaunch."""

    def __init__(self, worktree: str) -> None:
        self.worktree = worktree
        super().__init__(
            f"a merge is already in progress in {worktree}: an earlier conflict was never resolved. A human must finish it "
            f"-- resolve the conflict and commit in {worktree} -- then relaunch."
        )
```

Create `unlit/modules/workflow/application/logic/integrate.py`:

```python
from collections.abc import Iterable


def required_tip(value: object) -> str:
    """`value` as given, when it is a string that is not blank; otherwise
    `ValueError("merge_tip needs a non-empty tip ref, got <value!r>")`."""
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"merge_tip needs a non-empty tip ref, got {value!r}")
    return value


def merge_result(
    *,
    created: bool,
    conflict: bool = False,
    files: Iterable[str] = (),
    merged: str | None = None,
    already_merged: bool = False,
    detail: str = "",
) -> dict[str, object]:
    """The merge's report: `created`, `conflict`, `files` (a new list), `merged`, `already_merged` and `detail`, in that
    order, every key always present."""
    return {
        "created": created,
        "conflict": conflict,
        "files": list(files),
        "merged": merged,
        "already_merged": already_merged,
        "detail": detail,
    }


def says_already_up_to_date(output: str) -> bool:
    """Whether `output`, lower-cased and with each `-` read as a space, contains `already up to date`."""
    return "already up to date" in output.lower().replace("-", " ")


def listed_lines(output: str) -> list[str]:
    """Each line of `output` that is not blank, stripped, in order."""
    return [line.strip() for line in output.split("\n") if line.strip()]


def first_line(text: str) -> str:
    """The first line of `text` that is not blank, stripped, or `""` when there is none."""
    for line in text.split("\n"):
        if line.strip():
            return line.strip()
    return ""
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/domain/test_errors.py tests/modules/workflow/application/logic/test_integrate.py`
Expected: PASS (all rows).

- [ ] **Step 5: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/domain/errors.py unlit/modules/workflow/application/logic/integrate.py \
  tests/modules/workflow/domain/test_errors.py tests/modules/workflow/application/logic/test_integrate.py
git commit -m "feat(workflow): MergeInProgressError and the merge's pure rules"
```

---

### Task 2: The merge gate's rules

**Files:**
- Create: `unlit/modules/workflow/application/logic/merge_gate.py`
- Create: `tests/modules/workflow/application/logic/test_merge_gate.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `nul_separated(output: str) -> list[str]`
  - `touched(diffed: list[str], unmerged: list[str]) -> list[str]`
  - `has_conflict_markers(content: bytes) -> bool`
  - `dirty_paths(status: str) -> list[str]`
  - `merge_verdict(*, in_progress: bool, marked: list[str], dirty: list[str]) -> dict[str, str] | None`

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/application/logic/test_merge_gate.py`:

```python
import pytest

from unlit.modules.workflow.application.logic.merge_gate import (
    dirty_paths,
    has_conflict_markers,
    merge_verdict,
    nul_separated,
    touched,
)

MARKED = b"<<<<<<< ours\nkept\n=======\ntheirs\n>>>>>>> m5/story-b\n"


@pytest.mark.parametrize("content, marked", [
    pytest.param(MARKED, True, id="both markers"),
    pytest.param(b"<<<<<<< ours\r\nkept\r\n>>>>>>> theirs\r\n", True, id="both markers crlf"),
    pytest.param(b"Title\n=======\n\nBody text.\n", False, id="markdown underline only"),
    pytest.param(b"<<<<<<< only the opening marker\n", False, id="opening only"),
    pytest.param(b">>>>>>> only the closing marker\n", False, id="closing only"),
    pytest.param(b"text <<<<<<< mid-line\ntext >>>>>>> mid-line\n", False, id="markers mid line"),
    pytest.param(b"<<<<<<<no-space\n>>>>>>>no-space\n", False, id="markers without the space"),
    pytest.param(b"<<<<<<< \xff\xfe\n\x00\x80\n>>>>>>> \xfe\n", True, id="binary bytes around both markers"),
])
def test_has_conflict_markers(content, marked):
    assert has_conflict_markers(content) is marked


@pytest.mark.parametrize("output, names", [
    pytest.param('my notes.md\0café.md\0say "hi".md\0', ["my notes.md", "café.md", 'say "hi".md'], id="names kept unquoted"),
    pytest.param("a.js\0\0b.js", ["a.js", "b.js"], id="empty fields dropped"),
    pytest.param("", [], id="empty"),
])
def test_nul_separated(output, names):
    assert nul_separated(output) == names


@pytest.mark.parametrize("diffed, unmerged, names", [
    pytest.param(["a.js", "b.js"], ["b.js", "a.js"], ["a.js", "b.js"], id="unmerged names already diffed are not repeated"),
    pytest.param(["a.js"], ["c.js", "a.js", "b.js"], ["a.js", "c.js", "b.js"], id="new unmerged names follow in order"),
    pytest.param([], [], [], id="nothing"),
])
def test_touched(diffed, unmerged, names):
    assert touched(diffed, unmerged) == names


def test_dirty_paths():
    assert dirty_paths("?? scratch.txt\n M b.js\n\nUU a.js\n") == ["?? scratch.txt", "M b.js", "UU a.js"]
    assert dirty_paths("") == []


@pytest.mark.parametrize("in_progress, marked, dirty, verdict", [
    pytest.param(False, [], [], None, id="nothing wrong passes"),
    pytest.param(True, [], [], {"detail": "The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it."},
                 id="in progress alone"),
    pytest.param(False, ["a.js", "b.js"], [], {"detail": "The merge is not complete. Conflict markers remain in: a.js, b.js."},
                 id="markers alone"),
    pytest.param(False, [], ["?? scratch.txt", "M b.js"],
                 {"detail": "The merge is not complete. The working tree is not clean: ?? scratch.txt; M b.js."}, id="dirty alone"),
    pytest.param(True, ["a.js"], ["UU a.js", "?? scratch.txt"],
                 {"detail": "The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it. Conflict "
                            "markers remain in: a.js. The working tree is not clean: UU a.js; ?? scratch.txt."},
                 id="every failure in order"),
])
def test_merge_verdict(in_progress, marked, dirty, verdict):
    assert merge_verdict(in_progress=in_progress, marked=marked, dirty=dirty) == verdict
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_merge_gate.py`
Expected: FAIL — `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.merge_gate'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/workflow/application/logic/merge_gate.py`:

```python
_OPENING = b"<<<<<<< "
_CLOSING = b">>>>>>> "


def nul_separated(output: str) -> list[str]:
    """The fields of `output` split on NUL, empty ones dropped, each kept exactly as written."""
    return [name for name in output.split("\0") if name]


def touched(diffed: list[str], unmerged: list[str]) -> list[str]:
    """`diffed` in order, then each name of `unmerged` that `diffed` does not hold, in order."""
    return [*diffed, *(name for name in unmerged if name not in diffed)]


def has_conflict_markers(content: bytes) -> bool:
    """Whether some line of `content` starts with `<<<<<<< ` and some line starts with `>>>>>>> `, each marker seven
    characters and a space at the very start of its line. Lines are split as `bytes.splitlines` splits them; nothing is
    decoded."""
    lines = content.splitlines()
    return any(line.startswith(_OPENING) for line in lines) and any(line.startswith(_CLOSING) for line in lines)


def dirty_paths(status: str) -> list[str]:
    """Each line of a `git status --porcelain` listing that is not blank, stripped, in order."""
    return [line.strip() for line in status.split("\n") if line.strip()]


def merge_verdict(*, in_progress: bool, marked: list[str], dirty: list[str]) -> dict[str, str] | None:
    """`None` when no merge is in progress, no file is marked and nothing is dirty. Otherwise `{"detail": <text>}`, the
    text one line of sentences joined by a space: `The merge is not complete: a merge is still in progress (MERGE_HEAD
    exists); commit it.` when `in_progress`, else `The merge is not complete.`; then `Conflict markers remain in: <marked
    joined by ", ">.` when any is marked; then `The working tree is not clean: <dirty joined by "; ">.` when any is
    dirty."""
    if not in_progress and not marked and not dirty:
        return None
    if in_progress:
        sentences = ["The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it."]
    else:
        sentences = ["The merge is not complete."]
    if marked:
        sentences.append(f"Conflict markers remain in: {', '.join(marked)}.")
    if dirty:
        sentences.append(f"The working tree is not clean: {'; '.join(dirty)}.")
    return {"detail": " ".join(sentences)}
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_merge_gate.py`
Expected: PASS.

- [ ] **Step 5: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/merge_gate.py tests/modules/workflow/application/logic/test_merge_gate.py
git commit -m "feat(workflow): the merge gate's pure rules: touched names, conflict markers, dirty paths, verdict"
```

---

### Task 3: `WorktreeService.is_registered`

**Files:**
- Modify: `unlit/modules/workflow/application/services/worktree_service.py` (one new public method, placed just before
  `_resolved_base`; `ensure` and the private helpers unchanged)
- Modify: `tests/modules/workflow/application/services/test_worktree_service.py` (append two tests)

**Interfaces:**
- Consumes: the existing private `_is_registered(target, registered)` and `worktree_paths` (already imported there).
- Produces: `WorktreeService.is_registered(repo_dir: str, worktree: str) -> bool` — one
  `["-C", repo_dir, "worktree", "list", "--porcelain"]` call; true when listed as text or as the same place
  (`Files.same_place`); the folder need not exist; a `GitError` propagates.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/application/services/test_worktree_service.py` (it already imports `Path`, `pytest`,
`FakeFiles`, `FakeGitPort`, `FakeRepositoryLock`, `LIST`, `REPO`, `WT`, `StaleBaseService`, `WorktreeService`,
`GitError`, and defines `ONLY_REPO` and `LIVE_HERE`):

```python
@pytest.mark.parametrize("listing, worktree, folders, registered", [
    pytest.param(LIVE_HERE, WT, [Path(REPO), Path(WT)], True, id="listed as given"),
    pytest.param(LIVE_HERE, f"{WT}/", [Path(REPO), Path(WT)], True, id="listed with a trailing slash"),
    pytest.param(LIVE_HERE, f"{WT}/./", [Path(REPO), Path(WT)], True, id="listed spelled with a dot segment"),
    pytest.param(ONLY_REPO, WT, [Path(REPO), Path(WT)], False, id="not listed"),
    pytest.param(LIVE_HERE, WT, [Path(REPO)], True, id="listed but its folder is gone"),
])
def test_is_registered(listing, worktree, folders, registered):
    git = FakeGitPort({LIST: listing})
    lock = FakeRepositoryLock()
    service = WorktreeService(git, FakeFiles(folders=folders), lock, StaleBaseService(git, lock))

    assert service.is_registered(REPO, worktree) is registered
    assert git.calls == [list(LIST)]


def test_is_registered_propagates_a_failing_worktree_list():
    failure = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(LIST), exit_code=128)
    git = FakeGitPort({LIST: failure})
    lock = FakeRepositoryLock()
    service = WorktreeService(git, FakeFiles(), lock, StaleBaseService(git, lock))

    with pytest.raises(GitError) as raised:
        service.is_registered(REPO, WT)

    assert raised.value is failure
    assert git.calls == [list(LIST)]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_worktree_service.py -k is_registered`
Expected: FAIL — `AttributeError: 'WorktreeService' object has no attribute 'is_registered'` (6 failures).

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/application/services/worktree_service.py`, insert this method between the end of `ensure`
(its `return result`) and `def _resolved_base`:

```python
    def is_registered(self, repo_dir: str, worktree: str) -> bool:
        """Whether git has a worktree registered at `worktree` in the repository at `repo_dir`: `worktree` is one of the
        paths `git worktree list --porcelain` lists, as text or as the same place (a trailing `/` or a `.` segment is the
        same place). Its folder need not exist. Runs that one command; a `GitError` from it propagates."""
        return self._is_registered(worktree, worktree_paths(self._git.run(["-C", repo_dir, "worktree", "list", "--porcelain"])))
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_worktree_service.py`
Expected: PASS, the existing `test_ensure` and `test_no_forbidden_git_operation_runs_on_any_path` rows included.

- [ ] **Step 5: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/services/worktree_service.py \
  tests/modules/workflow/application/services/test_worktree_service.py
git commit -m "feat(workflow): WorktreeService.is_registered answers whether git has a worktree registered"
```

---

### Task 4: `IntegrateService.merge_tip`

**Files:**
- Create: `tests/modules/workflow/application/services/integrate_answers.py` (the merge half; Task 5 appends the gate half)
- Create: `tests/modules/workflow/application/services/test_integrate_service.py`
- Create: `unlit/modules/workflow/application/services/integrate_service.py`

**Interfaces:**
- Consumes: Task 1's `required_tip`, `merge_result`, `says_already_up_to_date`, `listed_lines`, `first_line`,
  `MergeInProgressError`; Task 3's `WorktreeService.is_registered(repo_dir, worktree)`; the existing
  `WorktreeService.ensure(branch, base, worktree, repo_dir, fast_forward=False) -> dict[str, object]`,
  `required_name(value, field)`, `required_absolute(value, field)`; `worktree_answers.porcelain(*records)`,
  `worktree_answers.refs(*names)`.
- Produces:
  - `IntegrateService(git: GitPort, worktree: WorktreeService)` with
    `merge_tip(repo_dir: object, worktree: object, integration_branch: object, base_branch: object, tip: object) -> dict[str, object]`.
  - In `integrate_answers.py` (used by Tasks 5 and 6): constants `REPO = "/abs/repo"`, `WT = "/abs/wt"`,
    `INTEGRATION = "m5-integrate"`, `BASE = "main"`, `TIP = "m5/story-a"`, `TIP_B = "m5/story-b"`, `TIP_SHA`,
    `MERGE_HEAD_SHA`, `MERGED`, `CONFLICT_MESSAGE`; argv builders `refs_argv(repo)`, `listing(repo)`,
    `origin_probe(repo)`, `add(repo, *rest)`, `counted(worktree, base)`, `merge_head(worktree)`,
    `ancestry(tip, worktree)`, `merge(tip, worktree)`, `unmerged(worktree)`, `lock(repo)`, `unlock(repo)`;
    `absent(argv) -> GitError` (exit 1, `no output`); answer builders `unregistered(repo, worktree, branch_existed=False)`,
    `registered(repo, worktree)`; call lists `fresh_calls(repo, worktree, branch_existed=False, journaled=True)`,
    `live_calls(repo, worktree)`. Every builder's `repo` defaults to `REPO` and `worktree` to `WT`.

- [ ] **Step 1: Write the answers file**

`ensure`'s real call order (read `worktree_service.py` to confirm): `for-each-ref`, `worktree list`, the origin probe,
then, when the worktree is not live, under the lock a second `worktree list` and the `worktree add`, then `rev-list
--count`. `FakeRepositoryLock(journal=git.calls)` puts `["lock", repo]` / `["unlock", repo]` into the call list, which is
why `fresh_calls` carries them when `journaled`.

Create `tests/modules/workflow/application/services/integrate_answers.py`:

```python
"""What git answers `IntegrateService.merge_tip` and `MergeGateService`, as `FakeGitPort` scripts: the arguments' usual
values, the argv of each command the two services run, git's printed answers, and the answers and calls of the states a
merge meets. Every builder takes the repository as `repo` (`/abs/repo` unless given) and the integration worktree as
`worktree` (`/abs/wt` unless given)."""

from tests.modules.workflow.application.services.worktree_answers import porcelain, refs
from unlit.modules.workflow.domain.errors import GitError

REPO = "/abs/repo"
WT = "/abs/wt"
INTEGRATION = "m5-integrate"
BASE = "main"
TIP = "m5/story-a"
TIP_B = "m5/story-b"
TIP_SHA = "7" * 40
MERGE_HEAD_SHA = "8" * 40
MERGED = "Merge made by the 'ort' strategy.\n a.js | 2 +-\n 1 file changed, 1 insertion(+), 1 deletion(-)\n"
CONFLICT_MESSAGE = (
    "Auto-merging a.js\nCONFLICT (content): Merge conflict in a.js\nAutomatic merge failed; fix conflicts and then commit the "
    "result."
)


def refs_argv(repo: str = REPO) -> tuple[str, ...]:
    """The argv that lists the repository's local branches."""
    return ("-C", repo, "for-each-ref", "--format=%(refname:short)", "refs/heads/")


def listing(repo: str = REPO) -> tuple[str, ...]:
    """The argv that lists the repository's registered worktrees."""
    return ("-C", repo, "worktree", "list", "--porcelain")


def origin_probe(repo: str = REPO) -> tuple[str, ...]:
    """The argv that asks whether `origin/main` resolves."""
    return ("-C", repo, "rev-parse", "--verify", "--quiet", "origin/main")


def absent(argv: tuple[str, ...]) -> GitError:
    """What git raises for `argv` when the ref or ancestry it asks about is not there: exit 1, no output."""
    return GitError("no output", argv=list(argv), exit_code=1)


def add(repo: str, *rest: str) -> tuple[str, ...]:
    """The argv of a `git worktree add` in the repository, `rest` after `add`."""
    return ("-C", repo, "worktree", "add", *rest)


def counted(worktree: str = WT, base: str = BASE) -> tuple[str, ...]:
    """The argv that counts the commits on the worktree's `HEAD` not on `base`."""
    return ("-C", worktree, "rev-list", "--count", f"{base}..HEAD")


def merge_head(worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether a merge is in progress."""
    return ("-C", worktree, "rev-parse", "--verify", "--quiet", "MERGE_HEAD")


def ancestry(tip: str = TIP, worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether `HEAD` already contains `tip`."""
    return ("-C", worktree, "merge-base", "--is-ancestor", tip, "HEAD")


def merge(tip: str = TIP, worktree: str = WT) -> tuple[str, ...]:
    """The argv that merges `tip` with `--no-ff` under git's own message."""
    return ("-C", worktree, "merge", "--no-ff", "--no-edit", tip)


def unmerged(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists the unmerged files, one per line."""
    return ("-C", worktree, "diff", "--name-only", "--diff-filter=U")


def lock(repo: str = REPO) -> tuple[str, ...]:
    """The event `FakeRepositoryLock` journals when the repository's lock is taken."""
    return ("lock", repo)


def unlock(repo: str = REPO) -> tuple[str, ...]:
    """The event `FakeRepositoryLock` journals when the repository's lock is released."""
    return ("unlock", repo)


def unregistered(repo: str = REPO, worktree: str = WT, branch_existed: bool = False) -> dict[tuple[str, ...], object]:
    """The answers of a repository holding `main` and the two stories (and the integration branch when `branch_existed`),
    with no origin and no worktree registered at `worktree`: both forms of `worktree add` succeed and the count is 0."""
    branches = (BASE, TIP, TIP_B, *([INTEGRATION] if branch_existed else []))
    return {listing(repo): porcelain((repo, BASE)), refs_argv(repo): refs(*branches), origin_probe(repo): absent(origin_probe(repo)),
            add(repo, worktree, "-b", INTEGRATION, BASE): "", add(repo, worktree, INTEGRATION): "", counted(worktree): "0\n"}


def registered(repo: str = REPO, worktree: str = WT) -> dict[tuple[str, ...], object]:
    """The answers of a repository whose integration branch is checked out at `worktree`, with no origin and no merge in
    progress; the count is 1."""
    return {listing(repo): porcelain((repo, BASE), (worktree, INTEGRATION)), merge_head(worktree): absent(merge_head(worktree)),
            refs_argv(repo): refs(BASE, INTEGRATION, TIP, TIP_B), origin_probe(repo): absent(origin_probe(repo)),
            counted(worktree): "1\n"}


def fresh_calls(repo: str = REPO, worktree: str = WT, branch_existed: bool = False, journaled: bool = True) -> list[tuple[str, ...]]:
    """`merge_tip`'s calls up to the ancestry probe when no worktree is registered: the registration check (no
    `MERGE_HEAD` probe), then `ensure` adding the worktree under the lock (its events included when `journaled`)."""
    added = add(repo, worktree, INTEGRATION) if branch_existed else add(repo, worktree, "-b", INTEGRATION, BASE)
    taken = [lock(repo)] if journaled else []
    released = [unlock(repo)] if journaled else []
    return [listing(repo), refs_argv(repo), listing(repo), origin_probe(repo), *taken, listing(repo), added, *released,
            counted(worktree)]


def live_calls(repo: str = REPO, worktree: str = WT) -> list[tuple[str, ...]]:
    """`merge_tip`'s calls up to the ancestry probe when the worktree is registered and live: the registration check,
    the `MERGE_HEAD` probe, then `ensure` reusing the worktree."""
    return [listing(repo), merge_head(worktree), refs_argv(repo), listing(repo), origin_probe(repo), counted(worktree)]
```

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/application/services/test_integrate_service.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_repository_lock import FakeRepositoryLock
from tests.modules.workflow.application.services.integrate_answers import (
    BASE,
    CONFLICT_MESSAGE,
    INTEGRATION,
    MERGE_HEAD_SHA,
    MERGED,
    REPO,
    TIP,
    TIP_B,
    TIP_SHA,
    WT,
    absent,
    add,
    ancestry,
    counted,
    fresh_calls,
    listing,
    live_calls,
    lock,
    merge,
    merge_head,
    origin_probe,
    refs_argv,
    registered,
    unlock,
    unmerged,
    unregistered,
)
from tests.modules.workflow.application.services.worktree_answers import porcelain, refs
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import GitError, MergeInProgressError

ARGS = {"repo_dir": REPO, "worktree": WT, "integration_branch": INTEGRATION, "base_branch": BASE, "tip": TIP}
FORBIDDEN = ("reset", "clean", "commit", "push", "prune", "--abort", "update-ref", "branch")
WRITES = ("merge", "update-ref", "push", "reset", "commit", "branch", "checkout")
LIVE = [Path(REPO), Path(WT)]
GONE = [Path(REPO)]
NOT_A_REPOSITORY = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(listing()), exit_code=128)
PROBE_BROKE = GitError("fatal: unable to read MERGE_HEAD", argv=list(merge_head()), exit_code=128)
BAD_TIP = GitError("fatal: Not a valid object name m5/no-such-story", argv=list(ancestry("m5/no-such-story")), exit_code=128)
CONFLICT = GitError(CONFLICT_MESSAGE, argv=list(merge(TIP_B)), exit_code=1)
TWO_CONFLICTS = GitError(
    "Auto-merging a.js\nCONFLICT (content): Merge conflict in a.js\nAuto-merging b.js\nCONFLICT (content): Merge conflict in "
    "b.js\nAutomatic merge failed; fix conflicts and then commit the result.", argv=list(merge(TIP_B)), exit_code=1,
)
LOCAL_EDITS = GitError(
    "error: Your local changes to the following files would be overwritten by merge:\n\tb.js\nPlease commit your changes or "
    "stash them before you merge.\nAborting", argv=list(merge("m5/story-c")), exit_code=2,
)
ORIGIN_ADD = add(REPO, WT, "-b", INTEGRATION, "origin/main")
NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(merge_head()), exit_code=None)


def result(**changes: object) -> dict[str, object]:
    return {"created": True, "conflict": False, "files": [], "merged": TIP, "already_merged": False, "detail": "", **changes}


def conflicted(files: list[str]) -> dict[str, object]:
    return result(created=False, conflict=True, files=files, merged=None, detail="Auto-merging a.js")


def a_fresh_merge(tip: str = TIP) -> dict[tuple[str, ...], object]:
    return {**unregistered(), ancestry(tip): absent(ancestry(tip)), merge(tip): MERGED}


def a_live_merge(tip: str = TIP, answer: object = MERGED) -> dict[tuple[str, ...], object]:
    return {**registered(), ancestry(tip): absent(ancestry(tip)), merge(tip): answer}


ROWS = [
    pytest.param(a_fresh_merge(), GONE, {}, result(), [*fresh_calls(), ancestry(), merge()],
                 id="a fresh worktree is cut from the local base when there is no origin"),
    pytest.param({**a_fresh_merge(), origin_probe(): f"{'6' * 40}\n", ORIGIN_ADD: "", counted(base="origin/main"): "0\n"}, GONE, {},
                 result(),
                 [listing(), refs_argv(), listing(), origin_probe(), lock(), listing(), ORIGIN_ADD, unlock(),
                  counted(base="origin/main"), ancestry(), merge()],
                 id="a fresh worktree is cut from origin base when origin resolves"),
    pytest.param(a_fresh_merge(), GONE, {}, result(), [*fresh_calls(), ancestry(), merge()],
                 id="a clean merge reports what was merged"),
    pytest.param(a_live_merge(TIP_B), LIVE, {"tip": TIP_B}, result(created=False, merged=TIP_B),
                 [*live_calls(), ancestry(TIP_B), merge(TIP_B)],
                 id="an existing worktree is reused after a MERGE_HEAD probe answering none"),
    pytest.param({**unregistered(branch_existed=True), ancestry(TIP_B): absent(ancestry(TIP_B)), merge(TIP_B): MERGED}, GONE,
                 {"tip": TIP_B}, result(merged=TIP_B), [*fresh_calls(branch_existed=True), ancestry(TIP_B), merge(TIP_B)],
                 id="a removed worktree is re-added on the existing branch without -b"),
    pytest.param(a_fresh_merge(TIP_SHA), GONE, {"tip": TIP_SHA}, result(merged=TIP_SHA),
                 [*fresh_calls(), ancestry(TIP_SHA), merge(TIP_SHA)],
                 id="a tip given as a sha is merged and reported as given"),
    pytest.param({**registered(), ancestry(): ""}, LIVE, {}, result(created=False, already_merged=True), [*live_calls(), ancestry()],
                 id="an already merged tip returns the no-op and never runs merge"),
    pytest.param(a_live_merge(answer="Already up to date.\n"), LIVE, {}, result(created=False, already_merged=True),
                 [*live_calls(), ancestry(), merge()], id="git saying already up to date is also the no-op"),
    pytest.param(a_live_merge(answer="Already up-to-date.\n"), LIVE, {}, result(created=False, already_merged=True),
                 [*live_calls(), ancestry(), merge()], id="git saying already up-to-date is also the no-op"),
    pytest.param({**a_live_merge(TIP_B, CONFLICT), unmerged(): "a.js\n"}, LIVE, {"tip": TIP_B}, conflicted(["a.js"]),
                 [*live_calls(), ancestry(TIP_B), merge(TIP_B), unmerged()],
                 id="a conflict is reported with its files and first line and left in progress"),
    pytest.param({**a_live_merge(TIP_B, TWO_CONFLICTS), unmerged(): "a.js\nb.js\n"}, LIVE, {"tip": TIP_B},
                 conflicted(["a.js", "b.js"]), [*live_calls(), ancestry(TIP_B), merge(TIP_B), unmerged()],
                 id="a conflict across several files lists them all in git's order"),
    pytest.param({**unregistered(), ancestry("m5/no-such-story"): BAD_TIP}, GONE, {"tip": "m5/no-such-story"}, BAD_TIP,
                 [*fresh_calls(), ancestry("m5/no-such-story")], id="a bad tip ref raises the ancestry probe's error"),
    pytest.param({**a_live_merge("m5/story-c", LOCAL_EDITS), unmerged(): ""}, LIVE, {"tip": "m5/story-c"}, LOCAL_EDITS,
                 [*live_calls(), ancestry("m5/story-c"), merge("m5/story-c"), unmerged()],
                 id="a merge refused with no unmerged file raises the merge's error"),
    pytest.param({**registered(), merge_head(): f"{MERGE_HEAD_SHA}\n"}, LIVE, {"tip": "m5/story-c"}, MergeInProgressError(WT),
                 [listing(), merge_head()], id="a merge in progress refuses before ensure runs"),
    pytest.param({listing(): porcelain((REPO, BASE), (WT, INTEGRATION)), merge_head(f"{WT}/./"): f"{MERGE_HEAD_SHA}\n"}, LIVE,
                 {"worktree": f"{WT}/./", "tip": TIP_B}, MergeInProgressError(f"{WT}/./"), [listing(), merge_head(f"{WT}/./")],
                 id="a differently spelled worktree path is still refused mid-merge"),
    pytest.param({**registered(), merge_head(): PROBE_BROKE}, LIVE, {"tip": TIP_B}, PROBE_BROKE, [listing(), merge_head()],
                 id="a MERGE_HEAD probe failing otherwise propagates"),
    pytest.param(a_fresh_merge(), GONE, {}, result(), [*fresh_calls(), ancestry(), merge()],
                 id="a worktree not yet registered skips the MERGE_HEAD probe"),
    pytest.param({**registered(), ancestry(TIP_B): ""}, LIVE, {"tip": TIP_B}, result(created=False, merged=TIP_B, already_merged=True),
                 [*live_calls(), ancestry(TIP_B)], id="a conflict a human resolved and committed is the no-op on relaunch"),
    pytest.param({listing(): NOT_A_REPOSITORY}, GONE, {}, NOT_A_REPOSITORY, [listing()],
                 id="a failing worktree list propagates before anything else"),
    pytest.param(a_fresh_merge(), GONE, {"worktree": Path(WT), "repo_dir": Path(REPO)}, result(), [*fresh_calls(), ancestry(), merge()],
                 id="paths given as path objects reach git as text"),
    pytest.param(a_fresh_merge(), GONE, {"worktree": f"  {WT} ", "repo_dir": f"{REPO}  "}, result(), [*fresh_calls(), ancestry(), merge()],
                 id="padded paths reach every git command stripped"),
    pytest.param({**registered(), merge_head(): NO_GIT}, LIVE, {}, NO_GIT, [listing(), merge_head()],
                 id="git that cannot start is never read as no merge in progress"),
]


def merged_tip(answers: dict[tuple[str, ...], object], folders: list[Path], when: dict[str, object]) -> tuple[object, FakeGitPort]:
    git = FakeGitPort(answers)
    lock_ = FakeRepositoryLock(journal=git.calls)
    service = IntegrateService(git, WorktreeService(git, FakeFiles(folders=folders), lock_, StaleBaseService(git, lock_)))
    try:
        outcome: object = service.merge_tip(**{**ARGS, **when})
    except (ValueError, GitError, MergeInProgressError) as error:
        outcome = error
    return outcome, git


def forbidden(argv: list[str]) -> bool:
    return bool(set(argv) & set(FORBIDDEN)) or ("checkout" in argv and "-f" in argv) or ("worktree" in argv and "remove" in argv)


def writes_the_base(argv: list[str]) -> bool:
    return len(argv) > 2 and argv[2] in WRITES and any(part == BASE or part.endswith(f"/{BASE}") for part in argv[3:])


@pytest.mark.parametrize("when, message", [
    pytest.param({"tip": ""}, "merge_tip needs a non-empty tip ref, got ''", id="empty tip"),
    pytest.param({"tip": "   "}, "merge_tip needs a non-empty tip ref, got '   '", id="blank tip"),
    pytest.param({"tip": None}, "merge_tip needs a non-empty tip ref, got None", id="none tip"),
    pytest.param({"integration_branch": ""}, "worktree.ensure needs a non-empty integration_branch name, got ''",
                 id="empty integration branch"),
    pytest.param({"integration_branch": None}, "worktree.ensure needs a non-empty integration_branch name, got None",
                 id="none integration branch"),
    pytest.param({"base_branch": "   "}, "worktree.ensure needs a non-empty base_branch name, got '   '", id="blank base branch"),
    pytest.param({"worktree": "relative/wt"}, "worktree.ensure needs an absolute path for worktree, got 'relative/wt'",
                 id="relative worktree"),
    pytest.param({"repo_dir": "relative/repo"}, "worktree.ensure needs an absolute path for repo_dir, got 'relative/repo'",
                 id="relative repo dir"),
])
def test_bad_arguments_raise_before_any_git_runs(when, message):
    outcome, git = merged_tip({}, [], when)

    assert (type(outcome), str(outcome)) == (ValueError, message)
    assert git.calls == []


@pytest.mark.parametrize("answers, folders, when, then, calls", ROWS)
def test_merge_tip(answers, folders, when, then, calls):
    outcome, git = merged_tip(answers, folders, when)

    assert git.calls == [list(argv) for argv in calls]
    if isinstance(then, GitError):
        assert outcome is then
    elif isinstance(then, MergeInProgressError):
        assert (type(outcome), str(outcome), getattr(outcome, "worktree", None)) == (MergeInProgressError, str(then), then.worktree)
    else:
        assert outcome == then
        assert list(outcome) == ["created", "conflict", "files", "merged", "already_merged", "detail"]
    assert not [argv for argv in git.calls if forbidden(argv) or writes_the_base(argv)]


def test_a_merge_a_no_op_a_conflict_and_a_refusal_run_no_forbidden_verb():
    only_repo = porcelain((REPO, BASE))
    live_here = porcelain((REPO, BASE), (WT, INTEGRATION))
    git = FakeGitPort({
        listing(): [only_repo, only_repo, only_repo, live_here, live_here, live_here, live_here, live_here],
        merge_head(): [absent(merge_head()), absent(merge_head()), f"{MERGE_HEAD_SHA}\n"],
        refs_argv(): [refs(BASE, TIP, TIP_B), refs(BASE, INTEGRATION, TIP, TIP_B), refs(BASE, INTEGRATION, TIP, TIP_B)],
        origin_probe(): absent(origin_probe()),
        add(REPO, WT, "-b", INTEGRATION, BASE): "",
        counted(): ["0\n", "1\n", "1\n"],
        ancestry(): [absent(ancestry()), ""],
        ancestry(TIP_B): absent(ancestry(TIP_B)),
        merge(): MERGED,
        merge(TIP_B): CONFLICT,
        unmerged(): "a.js\n",
    })
    lock_ = FakeRepositoryLock(journal=git.calls)
    service = IntegrateService(git, WorktreeService(git, FakeFiles(folders=LIVE), lock_, StaleBaseService(git, lock_)))

    fresh = service.merge_tip(**ARGS)
    again = service.merge_tip(**ARGS)
    conflict = service.merge_tip(**{**ARGS, "tip": TIP_B})
    with pytest.raises(MergeInProgressError) as refused:
        service.merge_tip(**{**ARGS, "tip": "m5/story-c"})

    assert (fresh, again, conflict) == (result(), result(created=False, already_merged=True), conflicted(["a.js"]))
    assert refused.value.worktree == WT
    assert git.calls == [list(argv) for argv in [
        *fresh_calls(), ancestry(), merge(),
        *live_calls(), ancestry(),
        *live_calls(), ancestry(TIP_B), merge(TIP_B), unmerged(),
        listing(), merge_head(),
    ]]
    assert not [argv for argv in git.calls if forbidden(argv) or writes_the_base(argv)]
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_integrate_service.py`
Expected: FAIL — `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.services.integrate_service'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/workflow/application/services/integrate_service.py`. The bare `raise` inside the `except`
re-raises the merge's own `GitError` (that very object) after the unmerged listing came back empty:

```python
from unlit.modules.workflow.application.logic.integrate import (
    first_line,
    listed_lines,
    merge_result,
    required_tip,
    says_already_up_to_date,
)
from unlit.modules.workflow.application.logic.worktree import required_absolute, required_name
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import GitError, MergeInProgressError


class IntegrateService:
    """Merges one story tip into the integration branch's worktree, leaving any conflict in progress for a resolver."""

    def __init__(self, git: GitPort, worktree: WorktreeService) -> None:
        self._git = git
        self._worktree = worktree

    def merge_tip(
        self, repo_dir: object, worktree: object, integration_branch: object, base_branch: object, tip: object,
    ) -> dict[str, object]:
        """Merge `tip` with `--no-ff` into `integration_branch`, checked out at `worktree` of the repository at `repo_dir`
        (made from `base_branch` when missing), and report it as
        `{"created", "conflict", "files", "merged", "already_merged", "detail"}`.

        A blank `tip`, `integration_branch` or `base_branch`, or a `worktree` or `repo_dir` that is not an absolute path,
        raises `ValueError` before git runs. A merge already in progress in a registered `worktree` raises
        `MergeInProgressError` before anything else runs. A tip `HEAD` already contains, or one git reports already up to
        date, is the no-op (`already_merged` true). A merge git refuses with unmerged files is left in progress and
        reported with `conflict` true, the files in git's order and the first line of git's message as `detail`; any other
        `GitError` propagates as it is. `merged` is `tip` exactly as given, `None` on a conflict. It never resets, cleans,
        commits, pushes, prunes, aborts a merge, forces a checkout, removes a worktree, moves a ref or writes the base."""
        tip = required_tip(tip)
        integration_branch = required_name(integration_branch, "integration_branch")
        base_branch = required_name(base_branch, "base_branch")
        wt = required_absolute(worktree, "worktree")
        repo = required_absolute(repo_dir, "repo_dir")
        self._refuse_unfinished_merge(repo, wt)
        created = bool(self._worktree.ensure(integration_branch, base_branch, wt, repo)["created"])
        if self._contains(wt, tip):
            return merge_result(created=created, merged=tip, already_merged=True)
        try:
            output = self._git.run(["-C", wt, "merge", "--no-ff", "--no-edit", tip])
        except GitError as error:
            files = listed_lines(self._git.run(["-C", wt, "diff", "--name-only", "--diff-filter=U"]))
            if not files:
                raise
            return merge_result(created=created, conflict=True, files=files, detail=first_line(error.message))
        if says_already_up_to_date(output):
            return merge_result(created=created, merged=tip, already_merged=True)
        return merge_result(created=created, merged=tip)

    def _refuse_unfinished_merge(self, repo: str, wt: str) -> None:
        if not self._worktree.is_registered(repo, wt):
            return
        try:
            self._git.run(["-C", wt, "rev-parse", "--verify", "--quiet", "MERGE_HEAD"])
        except GitError as error:
            if error.exit_code == 1:
                return
            raise
        raise MergeInProgressError(wt)

    def _contains(self, wt: str, tip: str) -> bool:
        try:
            self._git.run(["-C", wt, "merge-base", "--is-ancestor", tip, "HEAD"])
        except GitError as error:
            if error.exit_code == 1:
                return False
            raise
        return True
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_integrate_service.py`
Expected: PASS (8 refusals, 22 `test_merge_tip` rows, the four-call test).

- [ ] **Step 6: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: clean.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/workflow/application/services/integrate_answers.py \
  tests/modules/workflow/application/services/test_integrate_service.py \
  unlit/modules/workflow/application/services/integrate_service.py
git commit -m "feat(workflow): IntegrateService merges a story tip with --no-ff and leaves a conflict in progress"
```

---

### Task 5: `MergeGateService`

**Files:**
- Modify: `tests/modules/workflow/application/services/integrate_answers.py` (two imports, append the gate half)
- Create: `tests/modules/workflow/application/services/test_merge_gate_service.py`
- Create: `unlit/modules/workflow/application/services/merge_gate_service.py`

**Interfaces:**
- Consumes: Task 2's `nul_separated`, `touched`, `has_conflict_markers`, `dirty_paths`, `merge_verdict`; Task 4's
  `integrate_answers` (`WT`, `absent`, `merge_head`); `Files.is_file`, `Files.read_bytes`.
- Produces:
  - `MergeGateService(git: GitPort, files: Files)` with `measure_merge(worktree: str | Path) -> dict[str, object]` and
    `merge_completed_gate(result: object, worktree: str | Path) -> dict[str, str] | None`.
  - In `integrate_answers.py` (used by Task 6): `PARENT_SHA`, `MARKED`, `PLAIN`, `RESOLVED`, `IN_PROGRESS_DETAIL`;
    argv builders `status(worktree)`, `diff_head(worktree)`, `diff_unmerged(worktree)`, `first_parent(worktree)`,
    `diff_merge(worktree)`; `nul(*names) -> str`; answer builders `in_progress(worktree, printed, diffed, unmerged_names)`,
    `finished(worktree, printed, diffed)`; call lists `in_progress_calls(worktree)`, `finished_calls(worktree)`;
    `held(files: dict[str, bytes | str], worktree) -> FakeFiles`.

- [ ] **Step 1: Extend the answers file**

In `tests/modules/workflow/application/services/integrate_answers.py`, replace the import block with:

```python
from pathlib import Path

from tests.fakes.fake_files import FakeFiles
from tests.modules.workflow.application.services.worktree_answers import porcelain, refs
from unlit.modules.workflow.domain.errors import GitError
```

and append at the end of the file (two blank lines before it):

```python
PARENT_SHA = "9" * 40
MARKED = "<<<<<<< HEAD\nfrom story a\n=======\nfrom story b\n>>>>>>> m5/story-b\n"
PLAIN = "from story a\n"
RESOLVED = {"resolved": True, "files": ["a.js"], "summary": "kept both sides"}
IN_PROGRESS_DETAIL = (
    "The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it. Conflict markers remain in: "
    "a.js. The working tree is not clean: UU a.js."
)



def status(worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints the worktree's porcelain status, untracked files included."""
    return ("-C", worktree, "status", "--porcelain", "--untracked-files=all")


def diff_head(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists, NUL-separated, the files that differ from `HEAD`."""
    return ("-C", worktree, "diff", "--name-only", "-z", "HEAD")


def diff_unmerged(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists, NUL-separated, the unmerged files."""
    return ("-C", worktree, "diff", "--name-only", "-z", "--diff-filter=U")


def first_parent(worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether `HEAD` has a first parent."""
    return ("-C", worktree, "rev-parse", "--verify", "--quiet", "HEAD^1")


def diff_merge(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists, NUL-separated, the files that differ between `HEAD`'s first parent and `HEAD`."""
    return ("-C", worktree, "diff", "--name-only", "-z", "HEAD^1", "HEAD")


def nul(*names: str) -> str:
    """`names` as git's `-z` listing prints them: each followed by a NUL."""
    return "".join(f"{name}\0" for name in names)


def in_progress(worktree: str = WT, printed: str = "UU a.js\n", diffed: str = nul("a.js"), unmerged_names: str = nul("a.js"),
                ) -> dict[tuple[str, ...], object]:
    """The answers `measure_merge` meets with a merge in progress: `MERGE_HEAD` resolves, the status is `printed`, the files
    differing from `HEAD` are `diffed` and the unmerged ones `unmerged_names`."""
    return {merge_head(worktree): f"{MERGE_HEAD_SHA}\n", status(worktree): printed, diff_head(worktree): diffed,
            diff_unmerged(worktree): unmerged_names}


def finished(worktree: str = WT, printed: str = "", diffed: str = nul("a.js")) -> dict[tuple[str, ...], object]:
    """The answers `measure_merge` meets once a merge is committed: no `MERGE_HEAD`, the status is `printed`, `HEAD` has a
    first parent and the files differing from it are `diffed`."""
    return {merge_head(worktree): absent(merge_head(worktree)), status(worktree): printed,
            first_parent(worktree): f"{PARENT_SHA}\n", diff_merge(worktree): diffed}


def in_progress_calls(worktree: str = WT) -> list[tuple[str, ...]]:
    """`measure_merge`'s calls with a merge in progress."""
    return [merge_head(worktree), status(worktree), diff_head(worktree), diff_unmerged(worktree)]


def finished_calls(worktree: str = WT) -> list[tuple[str, ...]]:
    """`measure_merge`'s calls once a merge is committed and `HEAD` has a first parent."""
    return [merge_head(worktree), status(worktree), first_parent(worktree), diff_merge(worktree)]


def held(files: dict[str, bytes | str], worktree: str = WT) -> FakeFiles:
    """A `FakeFiles` holding each of `files`, keyed by its name under `worktree`."""
    return FakeFiles(files={Path(worktree) / name: body for name, body in files.items()}, folders=[Path(worktree)])
```

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/application/services/test_merge_gate_service.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.services.integrate_answers import (
    IN_PROGRESS_DETAIL,
    MARKED,
    PLAIN,
    RESOLVED,
    WT,
    absent,
    diff_merge,
    finished,
    finished_calls,
    first_parent,
    held,
    in_progress,
    in_progress_calls,
    merge_head,
    nul,
    status,
)
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.domain.errors import GitError

BINARY = b"<<<<<<< \xff\xfe\n\x00\x80\n>>>>>>> \xfe\n"
UNDERLINED = "Title\n=======\n\nBody.\n"
READ_ONLY = ("rev-parse", "status", "diff")


def measured(in_progress_: bool, printed: str, marked: list[str]) -> dict[str, object]:
    return {"merge_in_progress": in_progress_, "status": printed, "marked_files": marked}


MEASURES = [
    pytest.param(in_progress(), {"a.js": MARKED}, measured(True, "UU a.js\n", ["a.js"]), in_progress_calls(), ["a.js"],
                 id="a merge left in progress reports MERGE_HEAD its status and the marked file"),
    pytest.param(finished(), {"a.js": PLAIN}, measured(False, "", []), finished_calls(), ["a.js"], id="a finished merge reports nothing"),
    pytest.param(finished(diffed=nul("notes.md")), {"notes.md": MARKED}, measured(False, "", ["notes.md"]), finished_calls(),
                 ["notes.md"], id="a touched file holding both markers is marked"),
    pytest.param(finished(), {"a.js": PLAIN, "legacy.md": MARKED}, measured(False, "", []), finished_calls(), ["a.js"],
                 id="markers in a file the merge did not touch are ignored"),
    pytest.param(finished(diffed=nul("my notes.md")), {"my notes.md": MARKED}, measured(False, "", ["my notes.md"]),
                 finished_calls(), ["my notes.md"], id="an unusual name is read by its real name with a space"),
    pytest.param(finished(diffed=nul("café.md")), {"café.md": MARKED}, measured(False, "", ["café.md"]), finished_calls(),
                 ["café.md"], id="an unusual name is read by its real name with an accent"),
    pytest.param(finished(diffed=nul('say "hi".md')), {'say "hi".md': MARKED}, measured(False, "", ['say "hi".md']),
                 finished_calls(), ['say "hi".md'], id="an unusual name is read by its real name with a double quote"),
    pytest.param(finished(diffed=nul("blob.bin")), {"blob.bin": BINARY}, measured(False, "", ["blob.bin"]), finished_calls(),
                 ["blob.bin"], id="a touched binary file is scanned as bytes"),
    pytest.param(finished(diffed=nul("b.js")), {"a.js": PLAIN}, measured(False, "", []), finished_calls(), [],
                 id="a touched file that was deleted is skipped and never read"),
    pytest.param({**finished(), first_parent(): absent(first_parent())}, {"notes.md": MARKED}, measured(False, "", []),
                 [merge_head(), status(), first_parent()], [], id="a head with no parent touched nothing"),
    pytest.param(in_progress(printed="UU b.js\n", unmerged_names=nul("a.js", "b.js")), {"a.js": PLAIN, "b.js": MARKED},
                 measured(True, "UU b.js\n", ["b.js"]), in_progress_calls(), ["a.js", "b.js"],
                 id="an unmerged path missing from the diff is still read"),
    pytest.param(finished(diffed=nul("sub")), {"sub/inner.md": MARKED}, measured(False, "", []), finished_calls(), [],
                 id="a touched name that is a folder is skipped and never read"),
]

GATES = [
    pytest.param(finished(), {"a.js": PLAIN}, RESOLVED, None, finished_calls(), id="a finished merge passes"),
    pytest.param(in_progress(), {"a.js": MARKED}, None, {"detail": IN_PROGRESS_DETAIL}, in_progress_calls(),
                 id="a merge still in progress fails"),
    pytest.param(finished(printed="?? scratch.txt\n"), {"a.js": PLAIN}, RESOLVED,
                 {"detail": "The merge is not complete. The working tree is not clean: ?? scratch.txt."}, finished_calls(),
                 id="an untracked file fails a finished merge"),
    pytest.param(finished(printed=" M b.js\n"), {"a.js": PLAIN}, RESOLVED,
                 {"detail": "The merge is not complete. The working tree is not clean: M b.js."}, finished_calls(),
                 id="a modified file fails a finished merge"),
    pytest.param(finished(), {"a.js": MARKED}, RESOLVED, {"detail": "The merge is not complete. Conflict markers remain in: a.js."},
                 finished_calls(), id="a committed resolution that kept the markers fails"),
    pytest.param(finished(diffed=nul("README.md")), {"README.md": UNDERLINED}, RESOLVED, None, finished_calls(),
                 id="a touched file with only an underline passes"),
    pytest.param(in_progress(), {"a.js": MARKED}, RESOLVED, {"detail": IN_PROGRESS_DETAIL}, in_progress_calls(),
                 id="a resolver claiming resolved does not pass an unfinished merge"),
    pytest.param(finished(), {"a.js": PLAIN, "legacy.md": MARKED}, RESOLVED, None, finished_calls(),
                 id="markers in an untouched file are ignored"),
    pytest.param(in_progress(printed="UU a.js\n?? scratch.txt\n"), {"a.js": MARKED}, RESOLVED,
                 {"detail": "The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it. Conflict "
                            "markers remain in: a.js. The working tree is not clean: UU a.js; ?? scratch.txt."},
                 in_progress_calls(), id="every failure is named in order"),
]


@pytest.mark.parametrize("answers, files, then, calls, read", MEASURES)
def test_measure_merge(answers, files, then, calls, read):
    git = FakeGitPort(answers)
    fake = held(files)

    outcome = MergeGateService(git, fake).measure_merge(WT)

    assert outcome == then
    assert list(outcome) == ["merge_in_progress", "status", "marked_files"]
    assert git.calls == [list(argv) for argv in calls]
    assert fake.read == [Path(WT) / name for name in read]


@pytest.mark.parametrize("answers, files, result, then, calls", GATES)
def test_merge_completed_gate(answers, files, result, then, calls):
    git = FakeGitPort(answers)

    assert MergeGateService(git, held(files)).merge_completed_gate(result, WT) == then
    assert git.calls == [list(argv) for argv in calls]


def forced(argv: tuple[str, ...], exit_code: int, message: str = "forced failure") -> GitError:
    return GitError(message, argv=list(argv), exit_code=exit_code)


PROBE_BROKE = forced(merge_head(), 128)
STATUS_FAILED = forced(status(), 1)
DIFF_FAILED = forced(diff_merge(), 1)
PARENT_BROKE = forced(first_parent(), 128)
NOT_A_REPOSITORY = forced(merge_head(), 128, "fatal: not a git repository (or any of the parent directories): .git")
NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(merge_head()), exit_code=None)


@pytest.mark.parametrize("answers, failure, calls", [
    pytest.param({merge_head(): PROBE_BROKE}, PROBE_BROKE, [merge_head()], id="MERGE_HEAD probe exit 128"),
    pytest.param({**finished(), status(): STATUS_FAILED}, STATUS_FAILED, [merge_head(), status()], id="status exit 1"),
    pytest.param({**finished(), diff_merge(): DIFF_FAILED}, DIFF_FAILED, finished_calls(), id="diff exit 1"),
    pytest.param({**finished(), first_parent(): PARENT_BROKE}, PARENT_BROKE, [merge_head(), status(), first_parent()],
                 id="first parent probe exit 128"),
    pytest.param({merge_head(): NOT_A_REPOSITORY}, NOT_A_REPOSITORY, [merge_head()], id="not a repository"),
    pytest.param({merge_head(): NO_GIT}, NO_GIT, [merge_head()], id="git that cannot start"),
])
def test_a_git_failure_propagates_from_the_gate(answers, failure, calls):
    git = FakeGitPort(answers)

    with pytest.raises(GitError) as raised:
        MergeGateService(git, held({"a.js": PLAIN})).merge_completed_gate(RESOLVED, WT)

    assert raised.value is failure
    assert git.calls == [list(argv) for argv in calls]


@pytest.mark.parametrize("answers, files, result, then, calls", GATES)
def test_the_gate_asks_git_only_read_only_questions_about_the_worktree(answers, files, result, then, calls):
    git = FakeGitPort(answers)

    MergeGateService(git, held(files)).merge_completed_gate(result, WT)

    assert git.calls
    assert [argv for argv in git.calls if argv[:2] != ["-C", WT] or argv[2] not in READ_ONLY] == []


def test_measure_merge_reads_a_worktree_given_as_a_path_as_text():
    git = FakeGitPort(finished())

    outcome = MergeGateService(git, held({"a.js": MARKED})).measure_merge(Path(WT))

    assert outcome == measured(False, "", ["a.js"])
    assert git.calls == [list(argv) for argv in finished_calls()]
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_merge_gate_service.py`
Expected: FAIL — `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.services.merge_gate_service'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/workflow/application/services/merge_gate_service.py`:

```python
from pathlib import Path

from unlit.modules.workflow.application.logic.merge_gate import (
    dirty_paths,
    has_conflict_markers,
    merge_verdict,
    nul_separated,
    touched,
)
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.domain.errors import GitError


class MergeGateService:
    """Judges from git alone whether the merge in a worktree is finished."""

    def __init__(self, git: GitPort, files: Files) -> None:
        self._git = git
        self._files = files

    def measure_merge(self, worktree: str | Path) -> dict[str, object]:
        """What git says about the merge in `worktree`, changing nothing: `{"merge_in_progress", "status",
        "marked_files"}`, in that order. `merge_in_progress` is whether `MERGE_HEAD` exists; `status` is
        `git status --porcelain --untracked-files=all`'s output untouched; `marked_files` the files the merge touched that
        hold both conflict-marker lines, in git's order, read as bytes. While the merge is in progress the touched files
        are those that differ from `HEAD` and the unmerged ones; once committed, those that differ from `HEAD`'s first
        parent; a `HEAD` with no parent touched none. A touched name that is not a file is skipped, never read.

        Every git command is `-C <worktree>` and one of `rev-parse`, `status` and `diff`. A `GitError` other than a ref
        probe's exit 1 propagates, as does an `OSError` reading a touched file."""
        wt = str(worktree)
        in_progress = self._resolves(wt, "MERGE_HEAD")
        status = self._git.run(["-C", wt, "status", "--porcelain", "--untracked-files=all"])
        marked = [name for name in self._touched(wt, in_progress) if self._marked(Path(wt) / name)]
        return {"merge_in_progress": in_progress, "status": status, "marked_files": marked}

    def merge_completed_gate(self, result: object, worktree: str | Path) -> dict[str, str] | None:
        """`None` when the merge in `worktree` is finished (no `MERGE_HEAD`, a clean status, no touched file holding both
        conflict-marker lines); otherwise `{"detail": <one line naming each failure>}`. `result` is never read: a
        resolver's claim changes nothing. Every `GitError` propagates: never a pass, never a verdict."""
        measured = self.measure_merge(worktree)
        return merge_verdict(
            in_progress=bool(measured["merge_in_progress"]),
            marked=list(measured["marked_files"]),
            dirty=dirty_paths(str(measured["status"])),
        )

    def _resolves(self, wt: str, ref: str) -> bool:
        try:
            self._git.run(["-C", wt, "rev-parse", "--verify", "--quiet", ref])
        except GitError as error:
            if error.exit_code == 1:
                return False
            raise
        return True

    def _touched(self, wt: str, in_progress: bool) -> list[str]:
        if in_progress:
            return touched(
                nul_separated(self._git.run(["-C", wt, "diff", "--name-only", "-z", "HEAD"])),
                nul_separated(self._git.run(["-C", wt, "diff", "--name-only", "-z", "--diff-filter=U"])),
            )
        if not self._resolves(wt, "HEAD^1"):
            return []
        return nul_separated(self._git.run(["-C", wt, "diff", "--name-only", "-z", "HEAD^1", "HEAD"]))

    def _marked(self, path: Path) -> bool:
        return self._files.is_file(path) and has_conflict_markers(self._files.read_bytes(path))
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/`
Expected: PASS — the new file, and `test_integrate_service.py` still green over the extended answers file.

- [ ] **Step 6: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: clean.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/workflow/application/services/integrate_answers.py \
  tests/modules/workflow/application/services/test_merge_gate_service.py \
  unlit/modules/workflow/application/services/merge_gate_service.py
git commit -m "feat(workflow): MergeGateService measures a merge and judges it finished from git alone"
```

---

### Task 6: The seam replay runs the calls `am` recorded

**Files:**
- Create: `tests/modules/workflow/application/services/test_integrate_replay.py`

**Interfaces:**
- Consumes: `tests/modules/workflow/steps_recording.py`'s `CASES`, `Case`, `cases(*calls)`, `expand(value, folder)`;
  Tasks 4-5's services and `integrate_answers` builders (each called with `REPO = "/case/repo"` and
  `WT = "/case/integrate-wt"`).
- Produces: `R::test_every_recorded_integrate_case_is_mapped`, `R::test_a_refused_case_answers_what_am_recorded`
  (8 ids), `R::test_a_called_case_runs_the_calls_am_recorded` (15 ids); the sets `REFUSED`, `CALLED`, `REAL`.

How a called case is replayed: `case.observed["git_calls"]` holds exactly one key, the index of the recorded call among
the case's steps that have a `"call"` key. That step alone is run, on `/case`, with `SCRIPTS[case.id]` = (git's answers,
the files `FakeFiles` holds under the worktree, the folders that exist). Its answer must equal
`case.returned[index]` and `git.calls` must equal the recorded list, both with `<case>` expanded. A `{"$path": ...}`
argument becomes a `Path`. The lock journals into its own list, so `git.calls` holds argvs only. None of the 15
recorded calls or returns carries a `<sha:N>` placeholder (checked while writing this plan), so nothing is substituted.

- [ ] **Step 1: Write the replay**

Create `tests/modules/workflow/application/services/test_integrate_replay.py`:

```python
"""The `integrate` cases of the steps' seam recording, each mapped: the refused ones replayed on `IntegrateService` over
an empty `FakeGitPort`, and the one recorded call of each called case replayed on `IntegrateService` or
`MergeGateService` over `FakeGitPort` and `FakeFiles`, git's answers scripted by hand, the case folder `/case`."""

from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_repository_lock import FakeRepositoryLock
from tests.modules.workflow.application.services.integrate_answers import (
    CONFLICT_MESSAGE,
    MARKED,
    MERGED,
    PLAIN,
    TIP,
    TIP_B,
    absent,
    ancestry,
    finished,
    in_progress,
    merge,
    nul,
    registered,
    unmerged,
    unregistered,
)
from tests.modules.workflow.steps_recording import CASES, Case, cases, expand
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import GitError

FOLDER = Path("/case")
REPO = "/case/repo"
WT = "/case/integrate-wt"
REFUSED = frozenset({
    "integrate.bad_arguments_raise_before_any_git_invocation_empty_tip",
    "integrate.bad_arguments_raise_before_any_git_invocation_blank_tip",
    "integrate.bad_arguments_raise_before_any_git_invocation_none_tip",
    "integrate.bad_arguments_raise_before_any_git_invocation_empty_integration_branch",
    "integrate.bad_arguments_raise_before_any_git_invocation_none_integration_branch",
    "integrate.bad_arguments_raise_before_any_git_invocation_blank_base_branch",
    "integrate.bad_arguments_raise_before_any_git_invocation_relative_worktree",
    "integrate.bad_arguments_raise_before_any_git_invocation_relative_repo_dir",
})
CALLED = frozenset({
    "integrate.an_existing_branch_and_worktree_are_reused",
    "integrate.a_removed_worktree_is_re_added_on_the_existing_branch_without_b",
    "integrate.an_already_merged_tip_never_reaches_git_merge",
    "integrate.a_conflict_is_reported_and_left_in_progress",
    "integrate.a_worktree_not_yet_registered_skips_the_probe",
    "integrate.measure_merge_reports_a_merge_left_in_progress",
    "integrate.measure_merge_reports_a_finished_merge",
    "integrate.the_gate_passes_a_finished_merge",
    "integrate.the_gate_fails_a_merge_still_in_progress",
    "integrate.the_gate_fails_a_finished_merge_with_a_dirty_tree_untracked",
    "integrate.the_gate_fails_a_finished_merge_with_a_dirty_tree_modified",
    "integrate.the_gate_fails_a_committed_resolution_that_kept_the_markers",
    "integrate.the_gate_passes_a_touched_file_with_only_an_underline",
    "integrate.a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge",
    "integrate.the_gate_ignores_markers_in_a_file_the_merge_did_not_touch",
})
REAL = frozenset({
    "integrate.a_fresh_branch_is_cut_from_the_local_base_when_there_is_no_origin",
    "integrate.a_fresh_branch_is_cut_from_origin_base_when_origin_resolves",
    "integrate.a_clean_merge_reports_what_was_merged",
    "integrate.a_tip_given_as_a_commit_sha_is_merged_and_reported_as_given",
    "integrate.an_already_merged_tip_is_a_stable_no_op",
    "integrate.git_saying_already_up_to_date_is_also_the_no_op",
    "integrate.a_conflict_across_several_files_lists_them_all",
    "integrate.a_bad_tip_ref_raises_rather_than_reporting_a_conflict",
    "integrate.local_edits_the_merge_would_overwrite_raise_and_survive",
    "integrate.a_merge_left_in_progress_refuses_the_next_call",
    "integrate.a_differently_spelled_worktree_path_is_still_refused_mid_merge",
    "integrate.a_merge_head_probe_that_fails_otherwise_is_re_raised",
    "integrate.a_conflict_a_human_resolved_and_committed_is_merged_on_relaunch",
    "integrate.no_forbidden_git_operation_runs_on_any_path",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_both_markers",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_both_markers_crlf",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_markdown_underline_only",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_opening_only",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_closing_only",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_markers_mid_line",
    "integrate.a_touched_file_is_marked_only_with_both_marker_lines_markers_without_the_space",
    "integrate.markers_in_a_file_the_merge_did_not_touch_are_ignored",
    "integrate.a_touched_file_with_an_unusual_name_is_read_by_its_real_name_my_notes_md",
    "integrate.a_touched_file_with_an_unusual_name_is_read_by_its_real_name_cafe_md",
    "integrate.a_touched_file_with_an_unusual_name_is_read_by_its_real_name_say_hi_md",
    "integrate.a_touched_binary_file_is_scanned_as_bytes",
    "integrate.a_touched_file_that_was_deleted_is_skipped",
    "integrate.a_head_with_no_parent_has_nothing_touched",
    "integrate.the_gate_names_every_failure_in_order",
    "integrate.a_merge_head_probe_failing_otherwise_propagates_from_the_gate",
    "integrate.any_other_git_failure_propagates_from_the_gate_status_exit_1",
    "integrate.any_other_git_failure_propagates_from_the_gate_diff_exit_1",
    "integrate.any_other_git_failure_propagates_from_the_gate_first_parent_probe_exit_128",
    "integrate.the_gate_raises_for_a_worktree_that_is_not_a_repository",
})
CONFLICT = GitError(CONFLICT_MESSAGE, argv=list(merge(TIP_B, WT)), exit_code=1)
LIVE = [REPO, WT]
GONE = [REPO]
SCRIPTS: dict[str, tuple[dict[tuple[str, ...], object], dict[str, str], list[str]]] = {
    "integrate.an_existing_branch_and_worktree_are_reused": (
        {**registered(REPO, WT), ancestry(TIP_B, WT): absent(ancestry(TIP_B, WT)), merge(TIP_B, WT): MERGED}, {}, LIVE),
    "integrate.a_removed_worktree_is_re_added_on_the_existing_branch_without_b": (
        {**unregistered(REPO, WT, branch_existed=True), ancestry(TIP_B, WT): absent(ancestry(TIP_B, WT)), merge(TIP_B, WT): MERGED},
        {}, GONE),
    "integrate.an_already_merged_tip_never_reaches_git_merge": ({**registered(REPO, WT), ancestry(TIP, WT): ""}, {}, LIVE),
    "integrate.a_conflict_is_reported_and_left_in_progress": (
        {**registered(REPO, WT), ancestry(TIP_B, WT): absent(ancestry(TIP_B, WT)), merge(TIP_B, WT): CONFLICT,
         unmerged(WT): "a.js\n"}, {}, LIVE),
    "integrate.a_worktree_not_yet_registered_skips_the_probe": (
        {**unregistered(REPO, WT), ancestry(TIP, WT): absent(ancestry(TIP, WT)), merge(TIP, WT): MERGED}, {}, GONE),
    "integrate.measure_merge_reports_a_merge_left_in_progress": (in_progress(WT), {"a.js": MARKED}, [WT]),
    "integrate.measure_merge_reports_a_finished_merge": (finished(WT), {"a.js": PLAIN}, [WT]),
    "integrate.the_gate_passes_a_finished_merge": (finished(WT), {"a.js": PLAIN}, [WT]),
    "integrate.the_gate_fails_a_merge_still_in_progress": (in_progress(WT), {"a.js": MARKED}, [WT]),
    "integrate.the_gate_fails_a_finished_merge_with_a_dirty_tree_untracked": (
        finished(WT, printed="?? scratch.txt\n"), {"a.js": PLAIN, "scratch.txt": "left behind by the resolver\n"}, [WT]),
    "integrate.the_gate_fails_a_finished_merge_with_a_dirty_tree_modified": (
        finished(WT, printed=" M b.js\n"), {"a.js": PLAIN, "b.js": "left behind by the resolver\n"}, [WT]),
    "integrate.the_gate_fails_a_committed_resolution_that_kept_the_markers": (finished(WT), {"a.js": MARKED}, [WT]),
    "integrate.the_gate_passes_a_touched_file_with_only_an_underline": (
        finished(WT, diffed=nul("README.md")), {"README.md": "Title\n=======\n\nBody.\n"}, [WT]),
    "integrate.a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge": (in_progress(WT), {"a.js": MARKED}, [WT]),
    "integrate.the_gate_ignores_markers_in_a_file_the_merge_did_not_touch": (
        finished(WT), {"a.js": PLAIN, "legacy.md": "<<<<<<< ours\nkept\n=======\ntheirs\n>>>>>>> m5/story-b\n"}, [WT]),
}


def test_every_recorded_integrate_case_is_mapped():
    recorded = [case for case in CASES if case.call == "integrate"]
    ids = {case.id for case in recorded}

    assert (len(recorded), len(ids)) == (57, 57)
    assert [len(group) for group in (REFUSED, CALLED, REAL)] == [8, 15, 34]
    assert ids == REFUSED | CALLED | REAL
    assert all(case.observed["all_git_calls"] == [] for case in recorded if case.id in REFUSED)
    assert all(len(case.observed["git_calls"]) == 1 for case in recorded if case.id in CALLED)
    assert set(SCRIPTS) == CALLED


def selected(group: frozenset[str]) -> list[pytest.ParameterSet]:
    return [param for param in cases("integrate") if param.values[0].id in group]


def value(argument: Any) -> Any:
    if isinstance(argument, dict) and set(argument) == {"$path"}:
        return Path(expand(argument["$path"], FOLDER))
    return expand(argument, FOLDER)


def answered(git: FakeGitPort, files: FakeFiles, step: dict[str, Any]) -> dict[str, Any]:
    lock = FakeRepositoryLock()
    gate = MergeGateService(git, files)
    targets = {
        "merge_tip": IntegrateService(git, WorktreeService(git, files, lock, StaleBaseService(git, lock))).merge_tip,
        "measure_merge": gate.measure_merge,
        "merge_completed_gate": gate.merge_completed_gate,
    }
    arguments = {name: value(each) for name, each in step["args"].items()}
    try:
        return {"returned": targets[step["call"]](**arguments)}
    except ValueError as error:
        return {"raised": {"attributes": {}, "message": str(error), "type": type(error).__name__}}


@pytest.mark.parametrize("case", selected(REFUSED))
def test_a_refused_case_answers_what_am_recorded(case: Case):
    git = FakeGitPort()
    (step,) = case.given["do"]

    assert [answered(git, FakeFiles(), step)] == case.returned
    assert git.calls == []


@pytest.mark.parametrize("case", selected(CALLED))
def test_a_called_case_runs_the_calls_am_recorded(case: Case):
    ((index, calls),) = case.observed["git_calls"].items()
    step = [each for each in case.given["do"] if "call" in each][int(index)]
    answers, held, folders = SCRIPTS[case.id]
    git = FakeGitPort(answers)
    files = FakeFiles(files={Path(WT) / name: body for name, body in held.items()}, folders=[Path(each) for each in folders])

    assert answered(git, files, step) == expand(case.returned[int(index)], FOLDER)
    assert git.calls == expand(calls, FOLDER)
```

- [ ] **Step 2: Run the replay**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_integrate_replay.py`
Expected: PASS — 24 tests (1 + 8 + 15). The replay proves code Tasks 4-5 built, so it passes as written. If a `CALLED`
case fails, `unlit` differs from the recording: fix the service, never the case or the recording; if the difference
looks like a deviation, stop and report (none is expected, spec §4.7).

- [ ] **Step 3: Prove the mapping test bites**

Temporarily delete one id (for example `"integrate.the_gate_passes_a_finished_merge"`) from `CALLED`, run
`timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_integrate_replay.py::test_every_recorded_integrate_case_is_mapped`,
expect FAIL (`[8, 14, 34] == [8, 15, 34]`), then restore the id and rerun: PASS.

- [ ] **Step 4: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: clean.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/workflow/application/services/test_integrate_replay.py
git commit -m "test(workflow): replay the integrate cases of the steps' seam recording"
```

---

### Task 7: What each integrate git command does to a real repository

**Files:**
- Modify: `tests/git/modules/workflow/adapters/repos.py` (imports; append `make_tip`, `leave_a_conflict`)
- Create: `tests/git/modules/workflow/adapters/test_git_cli_integrate.py`

**Interfaces:**
- Consumes: `repos.py`'s `GIT`, `git(folder, *argv)`, `commit(folder, name, body)`, `init_repo(root)`,
  `registered(repo)`; `GitCli`; `GitError`.
- Produces: `make_tip(repo: Path, tmp: Path, branch: str, files: Mapping[str, str]) -> str` and
  `leave_a_conflict(repo: Path, wt: Path, tmp: Path) -> str` in `repos.py`;
  `G::test_what_each_integrate_command_does_to_a_repository` with the 17 ids of spec §5.7.

Facts pinned here, checked on git 2.56.1 while writing this plan: a conflicting `merge` exits 1, prints
`Auto-merging a.js` / `CONFLICT (content): Merge conflict in a.js` / `Automatic merge failed; ...` on stdout with an
empty stderr (so `GitError.message` starts `Auto-merging`); a merge blocked by a local edit exits 2 with
`error: Your local changes ... would be overwritten by merge` and leaves no unmerged path; `merge-base --is-ancestor`
of a bad ref exits 128 with `fatal: Not a valid object name ...`; `rev-parse --verify --quiet HEAD^1` on a root commit
exits 1 with no output; `-C` into a missing folder exits 128 with `fatal: cannot change to '...'`; `diff --name-only -z`
prints `café.md`, `my notes.md` and `say "hi".md` unquoted.

- [ ] **Step 1: Write the failing test file**

Create `tests/git/modules/workflow/adapters/test_git_cli_integrate.py`:

```python
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.git.modules.workflow.adapters.repos import GIT, commit, git, init_repo, leave_a_conflict, make_tip, registered
from unlit.modules.workflow.domain.errors import GitError

WT = "integrate-wt"
NAMES = ("my notes.md", "café.md", 'say "hi".md')


def a_base(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    commit(repo, "a.js", "shared line\n")
    commit(repo, "b.js", "shared line\n")
    return repo


def marked(repo: Path, **marks: str) -> tuple[Path, dict[str, str]]:
    return repo, {"main": git(repo, "rev-parse", "refs/heads/main").strip(), **marks}


def an_integration_worktree(tmp_path: Path) -> Path:
    repo = a_base(tmp_path)
    git(repo, "worktree", "add", "-q", str(tmp_path / WT), "-b", "m5-integrate", "main")
    return repo


def a_repository(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    return marked(a_base(tmp_path))


def a_root_commit(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    return marked(init_repo(tmp_path / "repo"))


def a_story(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = an_integration_worktree(tmp_path)
    return marked(repo, tip=make_tip(repo, tmp_path, "m5/story-a", {"a.js": "from story a\n"}))


def a_merged_story(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = a_story(tmp_path)
    git(tmp_path / WT, "merge", "--no-ff", "--no-edit", "m5/story-a")
    return repo, marks


def a_conflict_to_come(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = a_merged_story(tmp_path)
    return repo, {**marks, "tip_b": make_tip(repo, tmp_path, "m5/story-b", {"a.js": "from story b\n"})}


def a_conflict(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = a_base(tmp_path)
    return marked(repo, tip_b=leave_a_conflict(repo, tmp_path / WT, tmp_path))


def a_two_file_conflict(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = an_integration_worktree(tmp_path)
    make_tip(repo, tmp_path, "m5/story-a", {"a.js": "a from a\n", "b.js": "b from a\n"})
    make_tip(repo, tmp_path, "m5/story-b", {"a.js": "a from b\n", "b.js": "b from b\n"})
    git(tmp_path / WT, "merge", "--no-ff", "--no-edit", "m5/story-a")
    try:
        git(tmp_path / WT, "merge", "--no-ff", "--no-edit", "m5/story-b")
    except GitError:
        return marked(repo)
    raise AssertionError("the second story was expected to conflict")


def a_local_edit_in_the_way(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = a_merged_story(tmp_path)
    make_tip(repo, tmp_path, "m5/story-c", {"b.js": "from story c\n"})
    (tmp_path / WT / "b.js").write_text("uncommitted edit\n", encoding="utf-8")
    return repo, marks


def unusual_names_edited(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = a_base(tmp_path)
    for name in NAMES:
        commit(repo, name, "before\n")
    for name in NAMES:
        (repo / name).write_text("after\n", encoding="utf-8")
    return marked(repo)


def a_merged_story_deleting_a_file(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = an_integration_worktree(tmp_path)
    scratch = tmp_path / "scratch-m5-story-d"
    git(repo, "worktree", "add", "-q", str(scratch), "-b", "m5/story-d", "main")
    (scratch / "a.js").write_text("from story d\n", encoding="utf-8")
    git(scratch, "add", "--", "a.js")
    git(scratch, "rm", "-q", "--", "b.js")
    git(scratch, "commit", "-q", "-m", "work on m5/story-d")
    git(repo, "worktree", "remove", str(scratch))
    git(tmp_path / WT, "merge", "--no-ff", "--no-edit", "m5/story-d")
    return marked(repo)


def a_dirty_merged_story(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = a_merged_story(tmp_path)
    (tmp_path / WT / "scratch.txt").write_text("left behind by the resolver\n", encoding="utf-8")
    (tmp_path / WT / "b.js").write_text("left behind by the resolver\n", encoding="utf-8")
    return repo, marks


def a_removed_integration_worktree(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = an_integration_worktree(tmp_path)
    git(repo, "worktree", "remove", str(tmp_path / WT))
    return marked(repo)


def merge_head_of(wt: Path) -> str | None:
    try:
        return git(wt, "rev-parse", "--verify", "--quiet", "MERGE_HEAD").strip()
    except GitError:
        return None


def printed(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"stdout": out}


def exited(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"exit code": out.exit_code if isinstance(out, GitError) else 0}


def merge_commit(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"parents": git(tmp / WT, "rev-list", "--parents", "-n", "1", "HEAD").split()[1:],
            "subject": git(tmp / WT, "log", "-1", "--format=%s").strip()}


def mid_merge(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    lines = (tmp / WT / "a.js").read_text(encoding="utf-8").splitlines()
    return {**exited(repo, tmp, out), "merge head": merge_head_of(tmp / WT),
            "opening": any(line.startswith("<<<<<<< ") for line in lines), "closing": any(line.startswith(">>>>>>> ") for line in lines)}


def first_message_line(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"first line": str(out.message if isinstance(out, GitError) else out).splitlines()[0]}


def refused(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"non-zero": isinstance(out, GitError) and out.exit_code not in (None, 0), "merge head": merge_head_of(tmp / WT),
            "b.js": (tmp / WT / "b.js").read_text(encoding="utf-8"), "unmerged": git(tmp / WT, "diff", "--name-only", "--diff-filter=U")}


def listed(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"stdout": out, "registered": registered(repo)}


def filled(value: object, values: dict[str, str]) -> object:
    if isinstance(value, str):
        return value.format(**values)
    if isinstance(value, list):
        return [filled(each, values) for each in value]
    if isinstance(value, dict):
        return {key: filled(each, values) for key, each in value.items()}
    return value


MERGE_A = ["{tmp}/integrate-wt", "merge", "--no-ff", "--no-edit", "m5/story-a"]
MERGE_B = ["{tmp}/integrate-wt", "merge", "--no-ff", "--no-edit", "m5/story-b"]
MERGE_HEAD = ["{tmp}/integrate-wt", "rev-parse", "--verify", "--quiet", "MERGE_HEAD"]

INTEGRATE_COMMANDS = [
    pytest.param(a_story, MERGE_A, None, merge_commit,
                 {"parents": ["{main}", "{tip}"], "subject": "Merge branch 'm5/story-a' into m5-integrate"},
                 id="merge no-ff no-edit of a story makes a two-parent commit with git's message"),
    pytest.param(a_conflict_to_come, MERGE_B, "CONFLICT (content): Merge conflict in a.js", mid_merge,
                 {"exit code": 1, "merge head": "{tip_b}", "opening": True, "closing": True},
                 id="merge of a conflicting tip exits 1 and leaves MERGE_HEAD and both markers"),
    pytest.param(a_conflict_to_come, MERGE_B, "Automatic merge failed", first_message_line, {"first line": "Auto-merging a.js"},
                 id="the conflicting merge's stdout starts with Auto-merging"),
    pytest.param(a_merged_story, MERGE_A, None, printed, {"stdout": "Already up to date.\n"},
                 id="merge of a tip already contained prints Already up to date"),
    pytest.param(a_local_edit_in_the_way, ["{tmp}/integrate-wt", "merge", "--no-ff", "--no-edit", "m5/story-c"],
                 "would be overwritten by merge", refused,
                 {"non-zero": True, "merge head": None, "b.js": "uncommitted edit\n", "unmerged": ""},
                 id="merge refused by a local edit exits non-zero and leaves no MERGE_HEAD and the edit"),
    pytest.param(a_merged_story, ["{tmp}/integrate-wt", "merge-base", "--is-ancestor", "m5/story-a", "HEAD"], None, exited,
                 {"exit code": 0}, id="merge-base is-ancestor of a merged tip succeeds"),
    pytest.param(a_story, ["{tmp}/integrate-wt", "merge-base", "--is-ancestor", "m5/story-a", "HEAD"], "no output", exited,
                 {"exit code": 1}, id="merge-base is-ancestor of an unmerged tip exits 1"),
    pytest.param(a_story, ["{tmp}/integrate-wt", "merge-base", "--is-ancestor", "m5/no-such-story", "HEAD"],
                 "Not a valid object name", exited, {"exit code": 128}, id="merge-base is-ancestor of a bad ref exits 128"),
    pytest.param(a_two_file_conflict, ["{tmp}/integrate-wt", "diff", "--name-only", "--diff-filter=U"], None, printed,
                 {"stdout": "a.js\nb.js\n"}, id="diff name-only diff-filter U lists the unmerged files in order"),
    pytest.param(a_merged_story, MERGE_HEAD, "no output", exited, {"exit code": 1},
                 id="rev-parse verify quiet MERGE_HEAD exits 1 with no merge"),
    pytest.param(a_conflict, MERGE_HEAD, None, printed, {"stdout": "{tip_b}\n"},
                 id="rev-parse verify quiet MERGE_HEAD prints the tip mid-merge"),
    pytest.param(a_root_commit, ["{repo}", "rev-parse", "--verify", "--quiet", "HEAD^1"], "no output", exited, {"exit code": 1},
                 id="rev-parse verify quiet HEAD^1 on a root commit exits 1"),
    pytest.param(unusual_names_edited, ["{repo}", "diff", "--name-only", "-z", "HEAD"], None, printed,
                 {"stdout": 'café.md\0my notes.md\0say "hi".md\0'}, id="diff name-only -z HEAD lists the touched names unquoted"),
    pytest.param(a_merged_story_deleting_a_file, ["{tmp}/integrate-wt", "diff", "--name-only", "-z", "HEAD^1", "HEAD"], None,
                 printed, {"stdout": "a.js\0b.js\0"},
                 id="diff name-only -z HEAD^1 HEAD after a merge lists the tip's files including a deleted one"),
    pytest.param(a_dirty_merged_story, ["{tmp}/integrate-wt", "status", "--porcelain", "--untracked-files=all"], None, printed,
                 {"stdout": " M b.js\n?? scratch.txt\n"},
                 id="status porcelain untracked-files all lists an untracked and a modified file"),
    pytest.param(a_repository, ["{tmp}/not-a-repo", "rev-parse", "--verify", "--quiet", "MERGE_HEAD"], "cannot change to", exited,
                 {"exit code": 128}, id="rev-parse in a missing folder exits 128"),
    pytest.param(a_removed_integration_worktree, ["{repo}", "worktree", "list", "--porcelain"], None, listed,
                 {"stdout": "worktree {repo}\nHEAD {main}\nbranch refs/heads/main\n\n", "registered": ["{repo}"]},
                 id="worktree list porcelain stops listing a removed worktree"),
]


@pytest.mark.parametrize("arrange, argv, failure, observe, holds", INTEGRATE_COMMANDS)
def test_what_each_integrate_command_does_to_a_repository(
    tmp_path, arrange: Callable[[Path], tuple[Path, dict[str, str]]], argv: list[str], failure: str | None,
    observe: Callable[[Path, Path, str | GitError], dict[str, object]], holds: dict[str, object],
):
    repo, marks = arrange(tmp_path)
    values = {"repo": str(repo), "tmp": str(tmp_path), **marks}
    whole = ["-C", *(part.format(**values) for part in argv)]

    try:
        out: str | GitError = GIT.run(whole)
    except GitError as error:
        out = error

    assert (failure is None) == isinstance(out, str)
    if isinstance(out, GitError):
        assert failure in out.message
    assert observe(repo, tmp_path, out) == filled(holds, values)
    assert git(repo, "rev-parse", "refs/heads/main").strip() == marks["main"]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/git/modules/workflow/adapters/test_git_cli_integrate.py`
Expected: FAIL — `ImportError: cannot import name 'leave_a_conflict' from 'tests.git.modules.workflow.adapters.repos'`.

- [ ] **Step 3: Add the two repository helpers**

In `tests/git/modules/workflow/adapters/repos.py`, replace the import block at the top (below the module docstring) with:

```python
import shutil
from collections.abc import Mapping, Sequence
from contextlib import suppress
from pathlib import Path

from unlit.modules.workflow.adapters.git_cli import GitCli
from unlit.modules.workflow.domain.errors import GitError
```

and append at the end of the file (two blank lines before it):

```python
def make_tip(repo: Path, tmp: Path, branch: str, files: Mapping[str, str]) -> str:
    """Cut `branch` from `main` in a throwaway worktree under `tmp`, write and commit `files` there (each name to its
    text), then remove that worktree, so the story exists only as a branch. Returns the branch's commit."""
    scratch = tmp / f"scratch-{branch.replace('/', '-')}"
    git(repo, "worktree", "add", "-q", str(scratch), "-b", branch, "main")
    for name, body in files.items():
        (scratch / name).write_text(body, encoding="utf-8")
        git(scratch, "add", "--", name)
    git(scratch, "commit", "-q", "-m", f"work on {branch}")
    head = git(scratch, "rev-parse", "HEAD").strip()
    git(repo, "worktree", "remove", str(scratch))
    return head


def leave_a_conflict(repo: Path, wt: Path, tmp: Path) -> str:
    """Make stories `m5/story-a` and `m5/story-b`, each writing `a.js` its own way, add `wt` on a new `m5-integrate` cut
    from `main`, merge story-a into it, then merge story-b, which conflicts on `a.js` and is left in progress. Returns
    story-b's commit."""
    make_tip(repo, tmp, "m5/story-a", {"a.js": "from story a\n"})
    tip_b = make_tip(repo, tmp, "m5/story-b", {"a.js": "from story b\n"})
    git(repo, "worktree", "add", "-q", str(wt), "-b", "m5-integrate", "main")
    git(wt, "merge", "--no-ff", "--no-edit", "m5/story-a")
    with suppress(GitError):
        git(wt, "merge", "--no-ff", "--no-edit", "m5/story-b")
    return tip_b
```

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/git/modules/workflow/adapters/`
Expected: PASS — the 17 new rows, and `test_git_cli.py` / `test_git_cli_replay.py` unchanged and green.

- [ ] **Step 5: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: clean.

- [ ] **Step 6: Commit**

```bash
git add tests/git/modules/workflow/adapters/repos.py tests/git/modules/workflow/adapters/test_git_cli_integrate.py
git commit -m "test(workflow): what each integrate git command does to a real repository"
```

---

### Task 8: The maps

**Files:**
- Create: `docs/project/engine-test-map/test_integrate_step.md`
- Create: `docs/project/engine-test-map/steps_seam_integrate.md`
- Modify: `docs/project/engine-test-map/test_integrate.md` (its `Source:` paragraph)
- Modify: `docs/project/engine-test-map/README.md` (the **Layout** bullet)

**Interfaces:**
- Consumes: every test id of Tasks 1-7, cited verbatim.
- Produces: nothing code reads; the meta-tests `tests/architecture/test_map_rows_name_real_tests.py` and
  `tests/architecture/test_findings_name_their_closing.py` check both new maps.

- [ ] **Step 1: Write `test_integrate_step.md`**

Create `docs/project/engine-test-map/test_integrate_step.md` (39 rows in `## Tests`, one per `am` test function, its
`def` line number from `/home/mtts/Code/agent-manager-pin/tests/steps/test_integrate.py`; no row is `left`):

```markdown
# Test map: `am` `tests/steps/test_integrate.py`

Source: `am` at `74cc2a0`, `tests/steps/test_integrate.py`, which tests `src/agent_manager/steps/integrate.py`.
Card `6f22906b`. Two `am` files are named `test_integrate.py`; `tests/workflow/test_integrate.py` is
[test_integrate.md](test_integrate.md).

## Findings

1. **The step is proved in two halves, never on real git end to end.** The git tier may import only adapters and
   domain, and `IntegrateService` and `MergeGateService` are services, so no tier runs them over the real `GitCli`. `G`
   proves what each command the step issues does to a real repository; `S` and `M` prove that the services issue the
   right commands, with the right arguments, in the right order, and read each answer right, for every state, over
   `FakeGitPort` and `FakeFiles`. Every `G` row also proves the base `main` did not move. Milestone 5.
2. **`dirty_paths` strips each porcelain line**, so a staged and an unstaged modification (`M  b.js`, ` M b.js`) read
   alike in the verdict, as the recording pins (`M b.js`); the verdict is a sentence for a resolver, not a parse.
   Carried as recorded. Milestone 5, the maintainer's call.
3. **A touched file that cannot be read** (permissions) raises its `OSError` out of `measure_merge` and the gate, as
   in `am`; no test pins it. Milestone 5, the maintainer's call.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `MergeInProgressError` | `unlit/modules/workflow/domain/errors.py` |
| `_required_tip`, `_result`, `_says_already_up_to_date`, `_unmerged_files`'s line reading, `_first_line` | `required_tip`, `merge_result`, `says_already_up_to_date`, `listed_lines`, `first_line` in `unlit/modules/workflow/application/logic/integrate.py` |
| `_MARKER_OPEN`, `_MARKER_CLOSE`, `_nul_separated`, `_has_conflict_markers`, `_dirty_paths`, the verdict sentences of `merge_completed_gate` | `_OPENING`, `_CLOSING`, `nul_separated`, `has_conflict_markers` (over bytes), `dirty_paths`, `merge_verdict` in `unlit/modules/workflow/application/logic/merge_gate.py` |
| `_touched_files`'s union of diffed and unmerged names | `touched` in `logic/merge_gate.py`, plus `MergeGateService`'s `diff` calls |
| `_required_name`, `_required_absolute` | `required_name`, `required_absolute` in `logic/worktree.py`, as `WorktreeService` uses them |
| `_is_registered`, `worktree_paths` over the `worktree list` | `WorktreeService.is_registered(repo_dir, worktree)` |
| `_refuse_unfinished_merge`, `_already_contains`, `merge_tip`, `ensure` | `IntegrateService(git, worktree).merge_tip` in `unlit/modules/workflow/application/services/integrate_service.py`, which calls `WorktreeService.ensure` |
| `_ref_exists`, `measure_merge`, `merge_completed_gate` | `MergeGateService(git, files).measure_merge` / `.merge_completed_gate` in `unlit/modules/workflow/application/services/merge_gate_service.py`; a touched file is read through `Files.is_file` and `Files.read_bytes` |
| `git_runner=`, `run_git` | the `GitPort` given to each service |
| `_recorder`, `_is_add` | `FakeGitPort.calls`, compared whole |
| `_git`, `_head`, `_commit`, `_init_repo`, `repo`, `wt`, `_make_tip`, `_leave_a_conflict` | `git`, `commit`, `init_repo`, `make_tip`, `leave_a_conflict` in `tests/git/modules/workflow/adapters/repos.py`, and `G`'s arrangers |
| `_base_state`, `_parents`, `_merge_head`, `_porcelain` | `G`'s observers, and its check that `main` did not move |
| `_merge`, `BRANCH`, `RESOLVED`, `MARKED`, `_merged_cleanly` | `tests/modules/workflow/application/services/integrate_answers.py` |
| `FORBIDDEN_TOKENS`, `_assert_no_forbidden_git`, `READ_ONLY_SUBCOMMANDS`, `_assert_read_only_git` | `S`'s `forbidden` and `writes_the_base`, `M`'s `READ_ONLY` |

## Tests

Abbreviations: `E` is `tests/modules/workflow/domain/test_errors.py`; `U` is
`tests/modules/workflow/application/logic/test_integrate.py`; `UG` is
`tests/modules/workflow/application/logic/test_merge_gate.py`; `W` is
`tests/modules/workflow/application/services/test_worktree_service.py`; `S` is
`tests/modules/workflow/application/services/test_integrate_service.py`; `M` is
`tests/modules/workflow/application/services/test_merge_gate_service.py`; `G` is
`tests/git/modules/workflow/adapters/test_git_cli_integrate.py`; `R` is
`tests/modules/workflow/application/services/test_integrate_replay.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_bad_arguments_raise_before_any_git_invocation:185` | reshaped | `S::test_bad_arguments_raise_before_any_git_runs`, `U::test_required_tip`, `R::test_a_refused_case_answers_what_am_recorded` | the 8 ids; whole messages |
| `test_a_fresh_branch_is_cut_from_the_local_base_when_there_is_no_origin:202` | reshaped | `S::test_merge_tip[a fresh worktree is cut from the local base when there is no origin]`, `G::test_what_each_integrate_command_does_to_a_repository[merge no-ff no-edit of a story makes a two-parent commit with git's message]` | proved in two halves (Finding 1) |
| `test_a_fresh_branch_is_cut_from_origin_base_when_origin_resolves:241` | reshaped | `S::test_merge_tip[a fresh worktree is cut from origin base when origin resolves]` | the origin base itself is `test_worktree_service.py`'s, on real git `test_git_cli.py`'s |
| `test_a_clean_merge_reports_what_was_merged:258` | reshaped | `S::test_merge_tip[a clean merge reports what was merged]`, `G::test_what_each_integrate_command_does_to_a_repository[merge no-ff no-edit of a story makes a two-parent commit with git's message]` | proved in two halves (Finding 1) |
| `test_an_existing_branch_and_worktree_are_reused:280` | reshaped | `S::test_merge_tip[an existing worktree is reused after a MERGE_HEAD probe answering none]`, `R::test_a_called_case_runs_the_calls_am_recorded` | no `worktree add` in the calls |
| `test_a_removed_worktree_is_re_added_on_the_existing_branch_without_b:299` | reshaped | `S::test_merge_tip[a removed worktree is re-added on the existing branch without -b]`, `G::test_what_each_integrate_command_does_to_a_repository[worktree list porcelain stops listing a removed worktree]`, `R::test_a_called_case_runs_the_calls_am_recorded` | proved in two halves (Finding 1) |
| `test_a_tip_given_as_a_commit_sha_is_merged_and_reported_as_given:321` | reshaped | `S::test_merge_tip[a tip given as a sha is merged and reported as given]`, `U::test_required_tip` |  |
| `test_an_already_merged_tip_is_a_stable_no_op:336` | reshaped | `S::test_merge_tip[an already merged tip returns the no-op and never runs merge]`, `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of a merged tip succeeds]` | proved in two halves (Finding 1) |
| `test_an_already_merged_tip_never_reaches_git_merge:360` | reshaped | `S::test_merge_tip[an already merged tip returns the no-op and never runs merge]`, `R::test_a_called_case_runs_the_calls_am_recorded` | the whole call list ends at the ancestry probe |
| `test_git_saying_already_up_to_date_is_also_the_no_op:376` | reshaped | `S::test_merge_tip[git saying already up to date is also the no-op]`, `S::test_merge_tip[git saying already up-to-date is also the no-op]`, `U::test_says_already_up_to_date`, `G::test_what_each_integrate_command_does_to_a_repository[merge of a tip already contained prints Already up to date]` | the forced probe is a scripted answer |
| `test_a_conflict_is_reported_and_left_in_progress:400` | reshaped | `S::test_merge_tip[a conflict is reported with its files and first line and left in progress]`, `U::test_first_line`, `G::test_what_each_integrate_command_does_to_a_repository[merge of a conflicting tip exits 1 and leaves MERGE_HEAD and both markers]`, `G::test_what_each_integrate_command_does_to_a_repository[the conflicting merge's stdout starts with Auto-merging]`, `R::test_a_called_case_runs_the_calls_am_recorded` | proved in two halves (Finding 1) |
| `test_a_conflict_across_several_files_lists_them_all:427` | reshaped | `S::test_merge_tip[a conflict across several files lists them all in git's order]`, `U::test_listed_lines`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only diff-filter U lists the unmerged files in order]` | proved in two halves (Finding 1) |
| `test_a_bad_tip_ref_raises_rather_than_reporting_a_conflict:442` | reshaped | `S::test_merge_tip[a bad tip ref raises the ancestry probe's error]`, `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of a bad ref exits 128]` | proved in two halves (Finding 1) |
| `test_local_edits_the_merge_would_overwrite_raise_and_survive:455` | reshaped | `S::test_merge_tip[a merge refused with no unmerged file raises the merge's error]`, `G::test_what_each_integrate_command_does_to_a_repository[merge refused by a local edit exits non-zero and leaves no MERGE_HEAD and the edit]` | proved in two halves (Finding 1) |
| `test_a_merge_left_in_progress_refuses_the_next_call:487` | reshaped | `S::test_merge_tip[a merge in progress refuses before ensure runs]`, `E::test_merge_in_progress_error_names_the_worktree_and_who_must_finish_it`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse verify quiet MERGE_HEAD prints the tip mid-merge]` | nothing after the probe runs |
| `test_a_differently_spelled_worktree_path_is_still_refused_mid_merge:512` | reshaped | `S::test_merge_tip[a differently spelled worktree path is still refused mid-merge]`, `W::test_is_registered` |  |
| `test_a_merge_head_probe_that_fails_otherwise_is_re_raised:525` | reshaped | `S::test_merge_tip[a MERGE_HEAD probe failing otherwise propagates]` | the very `GitError` object |
| `test_a_worktree_not_yet_registered_skips_the_probe:549` | reshaped | `S::test_merge_tip[a worktree not yet registered skips the MERGE_HEAD probe]`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_a_conflict_a_human_resolved_and_committed_is_merged_on_relaunch:564` | reshaped | `S::test_merge_tip[a conflict a human resolved and committed is the no-op on relaunch]`, `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of a merged tip succeeds]` | proved in two halves (Finding 1) |
| `test_no_forbidden_git_operation_runs_on_any_path:602` | reshaped | `S::test_a_merge_a_no_op_a_conflict_and_a_refusal_run_no_forbidden_verb`, `S::test_merge_tip` | every `S` row checks the verbs and the base |
| `test_measure_merge_reports_a_merge_left_in_progress:658` | reshaped | `M::test_measure_merge[a merge left in progress reports MERGE_HEAD its status and the marked file]`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_measure_merge_reports_a_finished_merge:677` | reshaped | `M::test_measure_merge[a finished merge reports nothing]`, `R::test_a_called_case_runs_the_calls_am_recorded` | a `Path` worktree in the replay |
| `test_a_touched_file_is_marked_only_with_both_marker_lines:711` | reshaped | `UG::test_has_conflict_markers`, `M::test_measure_merge[a touched file holding both markers is marked]` | the 7 bodies, by id |
| `test_markers_in_a_file_the_merge_did_not_touch_are_ignored:725` | reshaped | `M::test_measure_merge[markers in a file the merge did not touch are ignored]` | the untouched file is never read |
| `test_a_touched_file_with_an_unusual_name_is_read_by_its_real_name:739` | reshaped | `M::test_measure_merge[an unusual name is read by its real name with a space]`, `M::test_measure_merge[an unusual name is read by its real name with an accent]`, `M::test_measure_merge[an unusual name is read by its real name with a double quote]`, `UG::test_nul_separated`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD lists the touched names unquoted]` | proved in two halves (Finding 1) |
| `test_a_touched_binary_file_is_scanned_as_bytes:749` | reshaped | `M::test_measure_merge[a touched binary file is scanned as bytes]`, `UG::test_has_conflict_markers` |  |
| `test_a_touched_file_that_was_deleted_is_skipped:765` | reshaped | `M::test_measure_merge[a touched file that was deleted is skipped and never read]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD^1 HEAD after a merge lists the tip's files including a deleted one]` | proved in two halves (Finding 1) |
| `test_a_head_with_no_parent_has_nothing_touched:779` | reshaped | `M::test_measure_merge[a head with no parent touched nothing]`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse verify quiet HEAD^1 on a root commit exits 1]` | proved in two halves (Finding 1) |
| `test_the_gate_passes_a_finished_merge:803` | reshaped | `M::test_merge_completed_gate[a finished merge passes]`, `M::test_the_gate_asks_git_only_read_only_questions_about_the_worktree`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_the_gate_fails_a_merge_still_in_progress:815` | reshaped | `M::test_merge_completed_gate[a merge still in progress fails]`, `R::test_a_called_case_runs_the_calls_am_recorded`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse verify quiet MERGE_HEAD prints the tip mid-merge]` | exact `detail` |
| `test_the_gate_fails_a_finished_merge_with_a_dirty_tree:837` | reshaped | `M::test_merge_completed_gate[an untracked file fails a finished merge]`, `M::test_merge_completed_gate[a modified file fails a finished merge]`, `UG::test_dirty_paths`, `G::test_what_each_integrate_command_does_to_a_repository[status porcelain untracked-files all lists an untracked and a modified file]` | both parameters; Finding 2 |
| `test_the_gate_fails_a_committed_resolution_that_kept_the_markers:856` | reshaped | `M::test_merge_completed_gate[a committed resolution that kept the markers fails]`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_the_gate_passes_a_touched_file_with_only_an_underline:878` | reshaped | `M::test_merge_completed_gate[a touched file with only an underline passes]`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge:892` | reshaped | `M::test_merge_completed_gate[a resolver claiming resolved does not pass an unfinished merge]`, `M::test_merge_completed_gate[a merge still in progress fails]`, `R::test_a_called_case_runs_the_calls_am_recorded` | the same `detail` with and without the claim |
| `test_the_gate_ignores_markers_in_a_file_the_merge_did_not_touch:909` | reshaped | `M::test_merge_completed_gate[markers in an untouched file are ignored]`, `R::test_a_called_case_runs_the_calls_am_recorded` |  |
| `test_the_gate_names_every_failure_in_order:924` | reshaped | `M::test_merge_completed_gate[every failure is named in order]`, `UG::test_merge_verdict` | exact `detail`, no newline |
| `test_a_merge_head_probe_failing_otherwise_propagates_from_the_gate:942` | reshaped | `M::test_a_git_failure_propagates_from_the_gate[MERGE_HEAD probe exit 128]` | the very `GitError` object |
| `test_any_other_git_failure_propagates_from_the_gate:966` | reshaped | `M::test_a_git_failure_propagates_from_the_gate[status exit 1]`, `M::test_a_git_failure_propagates_from_the_gate[diff exit 1]`, `M::test_a_git_failure_propagates_from_the_gate[first parent probe exit 128]` | all three parameters |
| `test_the_gate_raises_for_a_worktree_that_is_not_a_repository:985` | reshaped | `M::test_a_git_failure_propagates_from_the_gate[not a repository]`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse in a missing folder exits 128]` | proved in two halves (Finding 1) |

## Added

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| | added | `U::test_merge_result_has_every_key_in_order_with_defaults`, `U::test_first_line`, `U::test_listed_lines` | each rule alone |
| | added | `UG::test_touched`, `UG::test_merge_verdict[nothing wrong passes]`, `UG::test_merge_verdict[in progress alone]`, `UG::test_merge_verdict[markers alone]`, `UG::test_merge_verdict[dirty alone]` | each rule alone, whole values |
| | added | `UG::test_has_conflict_markers[binary bytes around both markers]` | bytes that are not UTF-8 |
| | added | `W::test_is_registered`, `W::test_is_registered_propagates_a_failing_worktree_list` | the registration test `merge_tip` and `ensure` share |
| | added | `S::test_merge_tip[a failing worktree list propagates before anything else]` |  |
| | added | `M::test_measure_merge[an unmerged path missing from the diff is still read]` |  |
| | added | `M::test_the_gate_asks_git_only_read_only_questions_about_the_worktree` | over every gate row |
| | added | `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of an unmerged tip exits 1]`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse verify quiet MERGE_HEAD exits 1 with no merge]` | the exit 1 the services read as "no" |
| | added | `S::test_merge_tip[paths given as path objects reach git as text]`, `S::test_merge_tip[padded paths reach every git command stripped]` | the stripped text reaches every `-C` |
| | added | `S::test_merge_tip[git that cannot start is never read as no merge in progress]`, `M::test_a_git_failure_propagates_from_the_gate[git that cannot start]` | only exit 1 is "no" |
| | added | `M::test_measure_merge[a touched name that is a folder is skipped and never read]`, `M::test_measure_merge_reads_a_worktree_given_as_a_path_as_text` |  |
```

- [ ] **Step 2: Write `steps_seam_integrate.md`**

Create `docs/project/engine-test-map/steps_seam_integrate.md` (57 rows, recording order: 23 `replayed`, 34 `left`):

```markdown
# Seam map: the `integrate` cases of the steps' recording

Source: card `6f22906b`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1); its 57 cases whose `call` is `integrate`. The `am` tests behind them are mapped in
[test_integrate_step.md](test_integrate_step.md).

Each replay runs on the case folder `/case`: `<case>` is that folder, a `$path` argument is a `Path`, and a called case
runs only its one recorded call (the index of `git_calls`), with git's answers and the files and folders `FakeFiles`
holds scripted by hand in `SCRIPTS`. A raised call is asserted by its class name and its whole message.

## Findings

1. **The real-repository cases are not replayed.** Each builds a real repository and records its final state, not
   every git call the step made; those that force an answer from git replace the runner for one command, and those
   that record several calls make them across several steps. Each is proved in two halves, as its row says
   ([test_integrate_step.md, Finding 1](test_integrate_step.md#findings)). Milestone 5.

## Tests

Abbreviations: as in [test_integrate_step.md](test_integrate_step.md#tests).

`R::test_every_recorded_integrate_case_is_mapped` fails the gate when the recording's `integrate` cases change: 57
unique ids, exactly the union of the disjoint sets `REFUSED` (8), `CALLED` (15) and `REAL` (34); every `REFUSED` case
recorded no git call; every `CALLED` case recorded exactly one call's git commands, and `SCRIPTS` scripts exactly the
`CALLED` cases.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `bad_arguments_raise_before_any_git_invocation_empty_tip` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_empty_tip]` |  |
| `bad_arguments_raise_before_any_git_invocation_blank_tip` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_blank_tip]` |  |
| `bad_arguments_raise_before_any_git_invocation_none_tip` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_none_tip]` |  |
| `bad_arguments_raise_before_any_git_invocation_empty_integration_branch` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_empty_integration_branch]` |  |
| `bad_arguments_raise_before_any_git_invocation_none_integration_branch` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_none_integration_branch]` |  |
| `bad_arguments_raise_before_any_git_invocation_blank_base_branch` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_blank_base_branch]` |  |
| `bad_arguments_raise_before_any_git_invocation_relative_worktree` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_relative_worktree]` |  |
| `bad_arguments_raise_before_any_git_invocation_relative_repo_dir` | replayed | `R::test_a_refused_case_answers_what_am_recorded[bad_arguments_raise_before_any_git_invocation_relative_repo_dir]` |  |
| `a_fresh_branch_is_cut_from_the_local_base_when_there_is_no_origin` | left | `S::test_merge_tip[a fresh worktree is cut from the local base when there is no origin]`, `G::test_what_each_integrate_command_does_to_a_repository[merge no-ff no-edit of a story makes a two-parent commit with git's message]` | real repositories (Finding 1); proved by the tests named |
| `a_fresh_branch_is_cut_from_origin_base_when_origin_resolves` | left | `S::test_merge_tip[a fresh worktree is cut from origin base when origin resolves]` | real repositories (Finding 1); proved by the test named |
| `a_clean_merge_reports_what_was_merged` | left | `S::test_merge_tip[a clean merge reports what was merged]`, `G::test_what_each_integrate_command_does_to_a_repository[merge no-ff no-edit of a story makes a two-parent commit with git's message]` | real repositories (Finding 1); proved by the tests named |
| `an_existing_branch_and_worktree_are_reused` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[an_existing_branch_and_worktree_are_reused]` | its one recorded call |
| `a_removed_worktree_is_re_added_on_the_existing_branch_without_b` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[a_removed_worktree_is_re_added_on_the_existing_branch_without_b]` | its one recorded call |
| `a_tip_given_as_a_commit_sha_is_merged_and_reported_as_given` | left | `S::test_merge_tip[a tip given as a sha is merged and reported as given]` | real repositories (Finding 1); proved by the test named |
| `an_already_merged_tip_is_a_stable_no_op` | left | `S::test_merge_tip[an already merged tip returns the no-op and never runs merge]`, `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of a merged tip succeeds]` | real repositories (Finding 1); proved by the tests named |
| `an_already_merged_tip_never_reaches_git_merge` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[an_already_merged_tip_never_reaches_git_merge]` | its one recorded call |
| `git_saying_already_up_to_date_is_also_the_no_op` | left | `S::test_merge_tip[git saying already up to date is also the no-op]`, `G::test_what_each_integrate_command_does_to_a_repository[merge of a tip already contained prints Already up to date]` | real repositories (Finding 1); proved by the tests named |
| `a_conflict_is_reported_and_left_in_progress` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[a_conflict_is_reported_and_left_in_progress]` | its one recorded call |
| `a_conflict_across_several_files_lists_them_all` | left | `S::test_merge_tip[a conflict across several files lists them all in git's order]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only diff-filter U lists the unmerged files in order]` | real repositories (Finding 1); proved by the tests named |
| `a_bad_tip_ref_raises_rather_than_reporting_a_conflict` | left | `S::test_merge_tip[a bad tip ref raises the ancestry probe's error]`, `G::test_what_each_integrate_command_does_to_a_repository[merge-base is-ancestor of a bad ref exits 128]` | real repositories (Finding 1); proved by the tests named |
| `local_edits_the_merge_would_overwrite_raise_and_survive` | left | `S::test_merge_tip[a merge refused with no unmerged file raises the merge's error]`, `G::test_what_each_integrate_command_does_to_a_repository[merge refused by a local edit exits non-zero and leaves no MERGE_HEAD and the edit]` | real repositories (Finding 1); proved by the tests named |
| `a_merge_left_in_progress_refuses_the_next_call` | left | `S::test_merge_tip[a merge in progress refuses before ensure runs]`, `E::test_merge_in_progress_error_names_the_worktree_and_who_must_finish_it` | real repositories (Finding 1); proved by the tests named |
| `a_differently_spelled_worktree_path_is_still_refused_mid_merge` | left | `S::test_merge_tip[a differently spelled worktree path is still refused mid-merge]`, `W::test_is_registered` | real repositories (Finding 1); proved by the tests named |
| `a_merge_head_probe_that_fails_otherwise_is_re_raised` | left | `S::test_merge_tip[a MERGE_HEAD probe failing otherwise propagates]` | real repositories (Finding 1); proved by the test named |
| `a_worktree_not_yet_registered_skips_the_probe` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[a_worktree_not_yet_registered_skips_the_probe]` | its one recorded call |
| `a_conflict_a_human_resolved_and_committed_is_merged_on_relaunch` | left | `S::test_merge_tip[a conflict a human resolved and committed is the no-op on relaunch]` | real repositories (Finding 1); proved by the test named |
| `no_forbidden_git_operation_runs_on_any_path` | left | `S::test_a_merge_a_no_op_a_conflict_and_a_refusal_run_no_forbidden_verb` | real repositories (Finding 1); proved by the test named |
| `measure_merge_reports_a_merge_left_in_progress` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[measure_merge_reports_a_merge_left_in_progress]` | its one recorded call |
| `measure_merge_reports_a_finished_merge` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[measure_merge_reports_a_finished_merge]` | its one recorded call |
| `a_touched_file_is_marked_only_with_both_marker_lines_both_markers` | left | `UG::test_has_conflict_markers[both markers]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_both_markers_crlf` | left | `UG::test_has_conflict_markers[both markers crlf]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_markdown_underline_only` | left | `UG::test_has_conflict_markers[markdown underline only]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_opening_only` | left | `UG::test_has_conflict_markers[opening only]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_closing_only` | left | `UG::test_has_conflict_markers[closing only]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_markers_mid_line` | left | `UG::test_has_conflict_markers[markers mid line]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_is_marked_only_with_both_marker_lines_markers_without_the_space` | left | `UG::test_has_conflict_markers[markers without the space]`, `M::test_measure_merge[a touched file holding both markers is marked]` | real repositories (Finding 1); proved by the tests named |
| `markers_in_a_file_the_merge_did_not_touch_are_ignored` | left | `M::test_measure_merge[markers in a file the merge did not touch are ignored]` | real repositories (Finding 1); proved by the test named |
| `a_touched_file_with_an_unusual_name_is_read_by_its_real_name_my_notes_md` | left | `M::test_measure_merge[an unusual name is read by its real name with a space]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD lists the touched names unquoted]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_with_an_unusual_name_is_read_by_its_real_name_cafe_md` | left | `M::test_measure_merge[an unusual name is read by its real name with an accent]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD lists the touched names unquoted]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_file_with_an_unusual_name_is_read_by_its_real_name_say_hi_md` | left | `M::test_measure_merge[an unusual name is read by its real name with a double quote]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD lists the touched names unquoted]` | real repositories (Finding 1); proved by the tests named |
| `a_touched_binary_file_is_scanned_as_bytes` | left | `M::test_measure_merge[a touched binary file is scanned as bytes]` | real repositories (Finding 1); proved by the test named |
| `a_touched_file_that_was_deleted_is_skipped` | left | `M::test_measure_merge[a touched file that was deleted is skipped and never read]`, `G::test_what_each_integrate_command_does_to_a_repository[diff name-only -z HEAD^1 HEAD after a merge lists the tip's files including a deleted one]` | real repositories (Finding 1); proved by the tests named |
| `a_head_with_no_parent_has_nothing_touched` | left | `M::test_measure_merge[a head with no parent touched nothing]`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse verify quiet HEAD^1 on a root commit exits 1]` | real repositories (Finding 1); proved by the tests named |
| `the_gate_passes_a_finished_merge` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_passes_a_finished_merge]` | its one recorded call |
| `the_gate_fails_a_merge_still_in_progress` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_fails_a_merge_still_in_progress]` | its one recorded call |
| `the_gate_fails_a_finished_merge_with_a_dirty_tree_untracked` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_fails_a_finished_merge_with_a_dirty_tree_untracked]` | its one recorded call |
| `the_gate_fails_a_finished_merge_with_a_dirty_tree_modified` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_fails_a_finished_merge_with_a_dirty_tree_modified]` | its one recorded call |
| `the_gate_fails_a_committed_resolution_that_kept_the_markers` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_fails_a_committed_resolution_that_kept_the_markers]` | its one recorded call |
| `the_gate_passes_a_touched_file_with_only_an_underline` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_passes_a_touched_file_with_only_an_underline]` | its one recorded call |
| `a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge]` | its one recorded call |
| `the_gate_ignores_markers_in_a_file_the_merge_did_not_touch` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_gate_ignores_markers_in_a_file_the_merge_did_not_touch]` | its one recorded call |
| `the_gate_names_every_failure_in_order` | left | `M::test_merge_completed_gate[every failure is named in order]` | real repositories (Finding 1); proved by the test named |
| `a_merge_head_probe_failing_otherwise_propagates_from_the_gate` | left | `M::test_a_git_failure_propagates_from_the_gate[MERGE_HEAD probe exit 128]` | real repositories (Finding 1); proved by the test named |
| `any_other_git_failure_propagates_from_the_gate_status_exit_1` | left | `M::test_a_git_failure_propagates_from_the_gate[status exit 1]` | real repositories (Finding 1); proved by the test named |
| `any_other_git_failure_propagates_from_the_gate_diff_exit_1` | left | `M::test_a_git_failure_propagates_from_the_gate[diff exit 1]` | real repositories (Finding 1); proved by the test named |
| `any_other_git_failure_propagates_from_the_gate_first_parent_probe_exit_128` | left | `M::test_a_git_failure_propagates_from_the_gate[first parent probe exit 128]` | real repositories (Finding 1); proved by the test named |
| `the_gate_raises_for_a_worktree_that_is_not_a_repository` | left | `M::test_a_git_failure_propagates_from_the_gate[not a repository]`, `G::test_what_each_integrate_command_does_to_a_repository[rev-parse in a missing folder exits 128]` | real repositories (Finding 1); proved by the tests named |
```

- [ ] **Step 3: Point the two other files at the new map**

In `docs/project/engine-test-map/test_integrate.md`, replace the line

```markdown
Card `a7d41c09`.
```

with

```markdown
Card `a7d41c09`. `am`'s `tests/steps/test_integrate.py` is mapped in
[test_integrate_step.md](test_integrate_step.md).
```

(the rows of `test_integrate.md` stay as they are). In `docs/project/engine-test-map/README.md`, replace the line

```markdown
  `## Carried from test_results.py`.
```

with

```markdown
  `## Carried from test_results.py`. Two `am` files named `test_integrate.py` exist; `tests/steps/test_integrate.py` is
  `test_integrate_step.md`.
```

- [ ] **Step 4: Run the map meta-tests**

Run: `timeout 300 uv run pytest -q tests/architecture`
Expected: PASS. A failure names the map line and the reference that does not resolve (a typo in an id's function
name or an alias); fix the map, never the meta-test.

- [ ] **Step 5: Run every gate**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/test_integrate_step.md docs/project/engine-test-map/steps_seam_integrate.md \
  docs/project/engine-test-map/test_integrate.md docs/project/engine-test-map/README.md
git commit -m "docs(test-map): map am's integrate step tests and its 57 recorded cases"
```

---

## Self-review (done while writing)

- **Spec coverage.** §1's deliverables: `MergeInProgressError` → Task 1; `logic/integrate.py` → Task 1;
  `logic/merge_gate.py` → Task 2; `is_registered` → Task 3; `IntegrateService` → Task 4; `MergeGateService` → Task 5;
  git tier → Task 7; replay → Task 6; two maps → Task 8. §4.1-§4.6 each have their task (see **The spec**'s mapping).
  §5.1 → Task 1 (`E`); §5.2 → Task 1 (`U`, all ids); §5.3 → Task 2 (`UG`: the seven `am` bodies plus the binary row,
  names with space / `é` / quote, `touched`, `dirty_paths`, the five verdict ids); §5.4 → Task 3 (five ids plus the
  propagation test); §5.5 → Task 4 (the 8 refusal ids, the 19 listed `test_merge_tip` ids plus three Review Focus rows,
  the four-call forbidden-verb test, a raised `GitError` asserted with `is`, every row checked for forbidden verbs and
  base writes); §5.6 → Task 5 (all listed ids, the three unusual-name rows renamed as stated, plus Review Focus rows);
  §5.7 → Task 7 (17 ids, each row asserting `main` did not move); §5.8 → Task 6; §6.1, §6.2 → Task 8, including the
  README and `test_integrate.md` sentences. §4.7: no deviation, `engine-deviations.md` untouched; Findings 2 and 3 of
  the step map carry the two considered ones. §7 is respected: no workflow binding, no controller, no `GitPort`/`Files`/
  fake/`GitCli` change, no README milestone-4 section.
- **Placeholders.** None: every code step carries the full file or the exact snippet and its place.
- **Type consistency.** `IntegrateService(git, worktree)` / `merge_tip(repo_dir, worktree, integration_branch,
  base_branch, tip)` and `MergeGateService(git, files)` / `measure_merge(worktree)` / `merge_completed_gate(result,
  worktree)` match across Tasks 4-6; `is_registered(repo_dir, worktree)` matches Tasks 3-4; the `integrate_answers`
  builders keep the signatures listed under Task 4's and Task 5's **Interfaces** in Tasks 4, 5 and 6
  (`fresh_calls(..., journaled=True)`, `in_progress(worktree, printed, diffed, unmerged_names)`,
  `finished(worktree, printed, diffed)`); `make_tip(repo, tmp, branch, files)` and `leave_a_conflict(repo, wt, tmp)`
  match spec §5.7.
- **Review Focus.** Five lines, each with its test placed in Tasks 4 and 5; a sixth candidate (a touched file that
  cannot be read) is Finding 3 of the step map, left unpinned as the spec decides.
<!-- task-pipeline: validated -->
