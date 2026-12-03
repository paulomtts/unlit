# 03.4.1.1 workflow: the `plan_check` step — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `plan_check` step (find a card's newest plan and whether Validate signed it; sign a plan off) into the `workflow` module as pure rules, a `Files` port with its disk adapter and fake, and a `PlanCheckService`, proved by `am`'s 41 tests reshaped and by the replay of the 41 recorded `plan_check` cases, with `short_id` moved to `kernel/logic/`.

**Architecture:** The pure rules (`VALIDATED_MARKER`, `matches_card`, `pick_plan`, `card_short_id`, `plans_directory`, `has_validated_plan`, `resolved_plan_path`, `marker_suffix`) live in `workflow/application/logic/plan_check.py`. Every file touch goes through the new read port `Files` (`list_names`, `read_text`, `append_text`), implemented on disk by `DiskFiles` over two new `LocalFiles` methods and in memory by `tests/fakes/fake_files.py::FakeFiles`. `PlanCheckService(files)` runs the two steps and returns plain dicts, byte-identical to `am`'s. Nothing is wired into `bootstrap/` or the controller.

**Tech Stack:** Python 3.13, pytest, ruff, `xarch` (profile `architecture/unlit/unlit.yaml`).

**Spec:** `docs/superpowers/specs/03-4-1-1-workflow-the-b0619ec5.md` (reproduced in full below, before the tasks).

**Every line of code in this plan was run once in a throwaway copy of the repository before the plan was written:** with all five tasks applied, `uv run pytest -q` (7875 passed, all 41 replayed cases among them), `uv run ruff check` and `uv run xarch check --strict` were green. Type it as given.

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Absolute imports only (`ruff.toml`, `TID252`); public functions carry a return annotation (`ANN201`; tests are exempt); `pytest.raises(ValueError)` always carries `match=` (`PT011`).
- `tests/scenario/` is frozen: `tests/scenario/recordings/seams/steps.json` is read, never written.
- The pinned `am` checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`) is read, never edited.
- The marker `<!-- task-pipeline: validated -->` and every error message stay byte-identical to `am`'s: the frozen recording asserts them.
- No `am`, `brd`, `AM_` or `am-key:` text a person or agent sees is added to `unlit/`.
- Run `uv run xarch where <path>` before creating each new file (each placement below was checked).
- No deviation from `am` is planned, so `docs/project/engine-deviations.md` is not edited. An implementer who finds an obvious defect fixes it and adds a section there (CLAUDE.md).
- `PlanCheckService` is not wired into `bootstrap/` or any controller; no contract type is added; the map README is not edited (story S7's).
- Tests in the tier their folder gives, no private names imported, nothing skipped or xfailed, no wall clock; every `pytest.param` has an `id`.
- Never loosen the profile, a guard, a gate or an existing test. If a guard blocks a shape below (for example `pass-through` on a `DiskFiles` method, or `dead-code`), stop and say so; do not work around it.
- Gates, green at the end of every task: `uv run pytest -q` (about 2 minutes; run as `timeout 600 uv run pytest -q`), `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. **A plan listed, then gone before it is read** (a race with another worktree or a cleanup) — the answer is `found: True, validated: False` with `error` `could not read <path>: [Errno 2] No such file or directory: '<path>'`, never a crash. Pinned by Task 4's `test_a_plan_gone_between_the_listing_and_the_read_is_unreadable_not_a_crash`.
2. **A plans folder that refuses listing** (`PermissionError`) — read as "no plan", like a missing folder (`am`'s choice, kept), and no file is read. Pinned by Task 4's `test_a_plans_folder_that_refuses_listing_reports_no_plan` over `FakeFiles.refused`, which `list_names` honours (Task 3's `a refused folder refuses listing` row).
3. **A plan with Windows line endings** — `read_text` reads `\r\n` and `\r` as `\n` (Python's universal newlines, what `am`'s `Path.read_text` and `LocalFiles.read_text` do), so the marker is appended after the last `\r\n` with no extra blank line and every existing byte is kept. The spec's port contract did not say this; this plan adds it to the contract and makes the fake translate the same way. Pinned by Task 3's `test_a_windows_or_old_mac_line_ending_is_read_as_a_newline` (disk) and the fake row of the same name, and Task 4's `test_a_plan_with_windows_line_endings_keeps_them_and_gains_the_marker_line`.
4. **A `plan_path` or a `worktree` with surrounding whitespace** (`"  docs/x.md  "`) — stripped before rooting, so the marked file is `<worktree>/docs/x.md`. Pinned by Task 2's rows `a plan path is stripped before it is rooted` and `the worktree is stripped before it roots`.
5. **`plans_dir` given as a `str` with a trailing `/`, and `mark_validated` on a folder** — the returned `path` has one slash (`os.path.join`'s), and marking a folder raises `IsADirectoryError` and writes nothing. Pinned by Task 4's `test_a_plans_dir_with_a_trailing_slash_gives_a_path_with_one_slash` and `test_marking_a_folder_raises_and_writes_nothing`.

---

# The spec

# Card 03.4.1.1 — workflow: the `plan_check` step

Card `b0619ec5`, story S1 of milestone 4. Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (below **M4**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below **P3**), sections 5 to 7.

## 1. What this card delivers

The deterministic step that answers "does this card already have a plan Validate signed off?" and the step that signs
one off, brought over from `am` at `74cc2a0` (`src/agent_manager/steps/plan_check.py`, 233 lines), with:

- the module's first file port, `Files` (the design's `FilesPort`, M4 §3 l. 61), its adapter and its fake;
- the 41 tests of `am`'s `tests/steps/test_plan_check.py`, reshaped, and their map
  `docs/project/engine-test-map/test_plan_check.md`;
- the replay of the 41 `plan_check` cases of `tests/scenario/recordings/seams/steps.json`, and their map
  `docs/project/engine-test-map/steps_seam_plan_check.md` (M4 §7 l. 133-136);
- `short_id` moved from `runs` to `kernel/logic/`, because `workflow` now needs it too.

The behaviour is `am`'s, byte for byte where the recording can see it. No deviation is decided by this spec; an
implementer who finds an obvious defect fixes it and writes a section of `docs/project/engine-deviations.md` (CLAUDE.md,
"Rules for every card").

## 2. Inherited constraints

- Code comes over as it is; a move may reshape layout, never behaviour (card text; P3 §5, l. 95-120).
- Placement follows the profile: pure rules in `application/logic/`, anything touching files behind a port in
  `application/ports/` with an adapter in `adapters/`, the sequence a service in `application/services/` (M4 §3,
  l. 52-73). `uv run xarch where <path>` before every new file.
- A port lands with its first user (M4 §3 l. 74-75): the service of this card uses `Files`, so it lands here.
- Tests in the tier their folder gives, no private names, nothing skipped, no wall clock (M4 §7 l. 126-131;
  `docs/project/testing.md`).
- One map per `am` test file and one `steps_seam_<step>.md` per step (M4 §7 l. 128-136).
- The engine speaks as `unlit` (P3 §5; card text). `plan_check.py` and its tests hold no `am`, `brd`, `AM_` or `am-key:`
  text a person or agent sees, so nothing is renamed. The marker `<!-- task-pipeline: validated -->` and every error
  message below stay byte-identical: the frozen recording asserts them.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only. `tests/scenario/` and the pinned `am`
  checkout are read, never edited. Never loosen the profile, a guard, a gate or a test.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone.

## 3. Placement (each checked with `uv run xarch where`)

| What | Path | Part / tier |
|---|---|---|
| `short_id` (moved) | `unlit/kernel/logic/short_id.py` | `kernel/logic/`; test `tests/kernel/logic/test_short_id.py` (unit) |
| Pure rules | `unlit/modules/workflow/application/logic/plan_check.py` | `application/logic/`; test `tests/modules/workflow/application/logic/test_plan_check.py` (unit) |
| Port | `unlit/modules/workflow/application/ports/files.py` | `application/ports/`; test `tests/modules/workflow/application/ports/test_files.py` (integration) |
| Service | `unlit/modules/workflow/application/services/plan_check_service.py` | `application/services/`; tests `tests/modules/workflow/application/services/test_plan_check_service.py` and `.../test_plan_check_replay.py` (integration); the test folder `tests/modules/workflow/application/services/` is new and needs an `__init__.py` |
| Adapter | `unlit/modules/workflow/adapters/disk_files.py` | `adapters/`; test `tests/modules/workflow/adapters/test_disk_files.py` (unit, real files under `tmp_path`) |
| Two infra methods | `unlit/infra/files.py` (`LocalFiles`) | `infra/`; tested through the adapter's tests |
| Fake | `tests/fakes/fake_files.py` | fake |
| Recording reader | `tests/modules/workflow/steps_recording.py` | support; later step cards reuse it |
| Maps | `docs/project/engine-test-map/test_plan_check.md`, `docs/project/engine-test-map/steps_seam_plan_check.md` | docs |

Why these shapes, so the planner need not rediscover them:

- **Service is a class.** The profile holds services to `classes: names: "*Service"`: `PlanCheckService(files: Files)`.
  It is not wired into `bootstrap/` or the controller here (the controller's use cases are S6's, M4 l. 154-155;
  `workflow`'s own `PackagedRoleFiles` and `LocalRepoDocReader` are the precedent of adapters that no `bootstrap/` code builds yet, and `xarch check --strict` is green with them).
- **Port name.** Ports are named "what the application needs, in its own words" and none in the repository carries a
  `Port` suffix (`RepoDocReader`, `RoleFiles`, `AttemptFiles`): the Protocol is `Files`. Its method names stay generic
  (`list_names`, `read_text`, `append_text`) because `docs_commit` and `dispatch` extend it later (M4 l. 61).
- **Adapter wraps infra and translates.** The profile requires every adapter to import `infra/` (`adapters.imports.must`)
  and lists a method that only forwards (`pass-through` guard, fails `--strict`). So `DiskFiles(files: LocalFiles)`
  does a real translation in each method (section 5.3), over two new `LocalFiles` methods.
- **`short_id` to `kernel/logic/`.** The profile's litmus for `application/logic/`: "If another module needs it too, it
  belongs in `kernel/logic/`". A copy in `workflow` would also trip `no-duplicates` (`min_statements: 4`).

## 4. Moving `short_id`

- `git mv unlit/modules/runs/application/logic/short_id.py unlit/kernel/logic/short_id.py`, and its test to
  `tests/kernel/logic/test_short_id.py`; content unchanged except the test's import.
- Repoint `runs/application/logic/task_branch.py`, `runs/application/logic/stack_geometry.py` and
  `tests/modules/runs/application/logic/test_stack_geometry.py` to `unlit.kernel.logic.short_id`.
- `docs/project/engine-test-map/test_dag.md`: row 18 (`Where each class went`) names the new file; rows 32-34 and the two `added` rows 133-134 name
  `tests/kernel/logic/test_short_id.py::...` with the same test names. `test_map_rows_name_real_tests.py` fails until
  they do.
- No behaviour change, so no deviation section. Grep `unlit/ tests/ docs/project/` for
  `runs.application.logic.short_id` and `runs/application/logic/short_id`: none may remain.

## 5. Observable behaviour

### 5.1 Pure rules — `application/logic/plan_check.py`

Public names (the `am` private helpers get public names so their tests need no private access):

- `VALIDATED_MARKER = "<!-- task-pipeline: validated -->"`. Matched by literal substring containment, never a regex.
- `matches_card(filename: object, card: str) -> bool`: `None` reads as `""`, anything else as `str(filename)`; false
  unless it ends `.md`; true iff the last `-`-separated segment of the stem equals `card`.
  `task-write-rows-a32af745.md` and `task-a32af745.md` match `a32af745`; `deadbeefa32af745.md` does not.
- `pick_plan(filenames: object, card: str) -> str | None`: `None` for `None`; else the lexicographically greatest name
  for which `matches_card` holds, `None` when none does.
- `card_short_id(card: object) -> str`: a `str` that fully matches `[0-9a-f]{8}` (`re.fullmatch`, so `"a32af745\n"`
  is refused) is returned as it is; any other `str` goes to `short_id`; a `Mapping` goes through `card.get("id")`,
  anything else through `getattr(card, "id", None)`, then `short_id`. Every refusal is `short_id`'s
  `ValueError("not a card id: <repr>")` — so `42` and `{"title": ...}` give `not a card id: None`.
- `plans_directory(plans_dir: object | None, repo_dir: object | None) -> str`: `str(plans_dir)` when given (an explicit
  one wins); else `str(Path(repo_dir) / ".claude" / "plans")`; with neither,
  `ValueError("plan_check.find_validated_plan needs plans_dir or repo_dir, got neither")`.
- `has_validated_plan(result: object) -> bool`: false for anything not a `Mapping`; else
  `bool(result.get("found")) and bool(result.get("validated"))`.
- `resolved_plan_path(plan_path: object, worktree: object | None) -> Path`: text is `""` for `None`, else
  `str(plan_path).strip()`; empty text raises `ValueError(f"plan_check.mark_validated needs a plan_path, got {plan_path!r}")`;
  an absolute path is returned as it is (the worktree ignored); a relative one is rooted at `str(worktree).strip()`,
  and when that is empty (`None`, `""`, `"   "`) raises
  `ValueError(f"plan_check.mark_validated got the relative plan_path {text!r} and no worktree to root it at (worktree={worktree!r})")`.
  Only `Path` joining and `Path.is_absolute()`: the logic part's `never uses` list forbids `resolve`/`absolute`.
- `marker_suffix(text: str) -> str`: `""` when `VALIDATED_MARKER in text`; else `"\n"` when `text` is non-empty and
  does not end with `"\n"`, followed by `VALIDATED_MARKER + "\n"`.

### 5.2 Port — `application/ports/files.py`

```python
class Files(Protocol):
    """Where the workflow's steps list folders and read and append files."""
    def list_names(self, folder: Path) -> list[str]: ...
    def read_text(self, path: Path) -> str: ...
    def append_text(self, path: Path, text: str) -> None: ...
```

Contract (each method's docstring says it):

- `list_names`: the entry names (files and folders) in `folder`, in no promised order; an `OSError` when it cannot
  (`FileNotFoundError` missing, `NotADirectoryError` a file, `PermissionError`).
- `read_text`: the file's whole text decoded as strict UTF-8. Raises, unchanged: `FileNotFoundError(2, "No such file or
  directory", str(path))` for a missing path, `IsADirectoryError(21, "Is a directory", str(path))` for a folder, any
  other `OSError` reading it, and `UnicodeDecodeError` for bytes that are not UTF-8. The exception's `str()` is what the
  real file system gives, since `find_validated_plan` writes it into its result.
- `append_text`: appends `text` encoded as UTF-8, byte for byte (no newline translation); every byte already in the
  file is kept; a missing file is created; the folder is not.

### 5.3 Adapter — `adapters/disk_files.py`, and `infra/files.py`

`LocalFiles` (infra) gains:

- `folder_entries(path: Path) -> list[Path]`: `list(path.iterdir())`; an `OSError` raises as it is.
- `append_bytes(path: Path, data: bytes) -> None`: opens `path` in binary append mode and writes `data`; an `OSError`
  raises as it is. Each with a one-line contract docstring.

`DiskFiles(Files)`, built over a `LocalFiles`:

- `list_names(folder)`: `[entry.name for entry in self._files.folder_entries(folder)]`.
- `read_text(path)`: `self._files.read_text(path)`; its `None` (missing) becomes
  `FileNotFoundError(2, "No such file or directory", str(path))`; `IsADirectoryError`, other `OSError` and
  `UnicodeDecodeError` from the existing `read_text` pass through unchanged (it reads with `encoding="utf-8"`, strict).
- `append_text(path, text)`: `self._files.append_bytes(path, text.encode("utf-8"))`.

### 5.4 Service — `application/services/plan_check_service.py`

`PlanCheckService(files: Files)`:

`find_validated_plan(card: object, plans_dir: object | None = None, *, repo_dir: object | None = None) -> dict[str, object]`

1. `card_short_id(card)` first, then `plans_directory(plans_dir, repo_dir)`: a bad card id or a missing folder
   argument raises `ValueError` before any `Files` call.
2. `files.list_names(Path(directory))`; an `OSError` gives `{"found": False, "path": "", "validated": False}` (a missing
   folder, a file where the folder should be).
3. `pick_plan(names, short)`; `None` gives the same not-found dict.
4. `path = os.path.join(directory, name)`; `files.read_text(Path(path))`. An `OSError` or `UnicodeDecodeError` gives
   `{"found": True, "path": path, "validated": False, "error": f"could not read {path}: {exc}"}`; success gives
   `{"found": True, "path": path, "validated": VALIDATED_MARKER in text}` with no `"error"` key.

`mark_validated(plan_path: object, worktree: object | None = None) -> dict[str, object]`

1. `resolved_plan_path(plan_path, worktree)` (its `ValueError` before any `Files` call: nothing read, nothing written).
2. `files.read_text(path)`; no `try`: `FileNotFoundError`, `IsADirectoryError`, `UnicodeDecodeError` and every other
   error reach the caller (the runtime records the phase failed), and nothing is appended.
3. `suffix = marker_suffix(text)`; empty → `{"path": str(path), "appended": False}` and no write (bytes identical);
   else `files.append_text(path, suffix)` → `{"path": str(path), "appended": True}`.

Results stay plain dicts: the recording compares dicts, and the runtime cards (S6) carry step results as JSON values.
`am`'s `list=`/`read=` callable parameters and its `list_dir`/`read_file` defaults are not brought over: the port
replaces them (a layout change, recorded in the map's `Where each name went`).

### 5.5 Fake — `tests/fakes/fake_files.py`

`FakeFiles(files: Mapping[Path, bytes | str] | None = None, folders: Iterable[Path] = (), refused: Mapping[Path, OSError] | None = None)`:
holds `files: dict[Path, bytes]` (a `str` stored as its UTF-8 bytes), `folders: set[Path]` (a file's or folder's
parents count as folders), `refused: dict[Path, OSError]`, and records `listed: list[Path]` and `read: list[Path]`.

- `list_names`: records; `refused[folder]` raised when present; a path in `files` → `NotADirectoryError(20, "Not a directory", str(folder))`; not in `folders`
  → `FileNotFoundError(2, "No such file or directory", str(folder))`; else the sorted names of its direct children.
- `read_text`: records; `refused[path]` raised when present; a folder → `IsADirectoryError(21, "Is a directory",
  str(path))`; missing → `FileNotFoundError(2, "No such file or directory", str(path))`; else
  `bytes.decode("utf-8")` (strict, so a real `UnicodeDecodeError` with the real message).
- `append_text`: a folder → `IsADirectoryError`; parent not a folder → `FileNotFoundError`; else appends the UTF-8
  bytes.

The fake's error texts equal the adapter's (sections 5.2-5.3): `test_files.py` pins the fake's, `test_disk_files.py` the
real ones, with the same expected strings, so the replay over the fake proves what the real step answers.

## 6. Tests

All test files new unless stated. Names follow `am`'s; `am` tests that asserted private helpers are driven through the
public names of 5.1.

### 6.1 Unit — `tests/modules/workflow/application/logic/test_plan_check.py` (pure, no fake, no files)

| Test | `am` test | Proves |
|---|---|---|
| `test_the_marker_is_the_exact_literal_validate_writes` | same | the constant's text |
| `test_a_plan_matches_when_the_short_id_is_its_final_segment` | same | |
| `test_one_cards_plan_never_answers_for_another` | same | incl. `deadbeefa32af745.md` |
| `test_only_md_files_match` | same | |
| `test_a_missing_or_non_string_filename_matches_nothing` | same | `None`, `""` |
| `test_the_newest_matching_plan_wins` | same | lexicographic last |
| `test_pick_plan_is_none_when_nothing_matches` | same | incl. `None` listing |
| `test_an_already_short_lowercase_id_passes_straight_through` | same | via `card_short_id` |
| `test_a_full_uuid_resolves_through_short_id` | `test_a_full_uuid_resolves_through_dag_short_id` | dashed, dashless, upper |
| `test_a_card_mapping_or_object_resolves_via_its_id_field` | same | |
| `test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing` | same | table, one `pytest.param` per bad id with an `id`, whole message asserted |
| `test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins` | same | via `plans_directory` |
| `test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run` | same | whole message |
| `test_the_gate_is_closed_for_anything_that_is_not_a_result_dict` | same | `None`, `{}`, `"found"`, a non-mapping object |
| `test_the_plan_path_is_absolute_as_given_or_rooted_at_the_worktree` | added | `resolved_plan_path` table |
| `test_the_suffix_is_empty_for_a_marked_text_and_ends_every_other_with_the_marker_line` | added | `marker_suffix` table: `""`, `"# plan\n"`, `"# plan"`, prose quoting the marker |

### 6.2 Integration — `tests/modules/workflow/application/services/test_plan_check_service.py` (service over `FakeFiles`)

Fixed root `Path("/repo")`; no real file system.

| Test | `am` test |
|---|---|
| `test_a_missing_plans_directory_is_a_normal_answer_not_a_failure` | same |
| `test_a_listable_directory_with_no_matching_plan_finds_nothing` | same |
| `test_validated_only_when_the_marker_is_literally_present` | same |
| `test_a_plan_that_merely_discusses_the_marker_still_counts` | same |
| `test_a_near_miss_marker_is_not_validated` | same |
| `test_the_newest_plan_on_disk_decides` | same |
| `test_the_card_may_arrive_as_a_uuid_or_a_mapping` | same |
| `test_the_repo_dir_default_finds_the_plans_under_dot_claude` | same |
| `test_an_unreadable_plan_is_found_but_not_validated_and_says_why` | same; `refused` holds `PermissionError(13, "EACCES: permission denied")` in place of `am`'s `read=` |
| `test_a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash` | same; exact `error` text |
| `test_a_directory_named_like_a_plan_is_unreadable_not_a_crash` | same; exact `[Errno 21]` text |
| `test_a_plans_dir_that_is_a_file_reports_no_plan` | same |
| `test_a_successful_read_carries_no_error_key` | same |
| `test_the_gate_wants_both_found_and_validated` | same |
| `test_the_gate_is_closed_for_an_unreadable_plan` | same |
| `test_a_bad_card_id_or_no_folder_raises_before_any_folder_is_listed` | added: `listed == []` and `read == []` |
| `test_marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line` | same |
| `test_marking_a_plan_twice_leaves_the_bytes_identical` | same |
| `test_a_plan_with_no_trailing_newline_gains_one_before_the_marker` | same |
| `test_a_marked_plan_reads_back_as_validated_through_find_validated_plan` | same |
| `test_a_relative_plan_path_is_rooted_at_the_worktree` | same; a decoy at the relative path's other reading stays unchanged |
| `test_a_relative_plan_path_without_a_worktree_is_a_caller_bug` | same; param `None`/`""`/`"   "`; file unchanged, `read == []` |
| `test_a_missing_plan_file_is_not_swallowed` | same; whole message |
| `test_a_plan_whose_prose_mentions_the_marker_is_left_untouched` | same |
| `test_an_empty_plan_becomes_exactly_the_marker_line` | same |
| `test_a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched` | same; bytes unchanged |
| `test_an_absolute_plan_path_ignores_the_worktree` | same |
| `test_an_empty_plan_path_is_a_caller_bug` | same; param `None`/`""`/`"   "`; nothing read or written |

Why integration and not unit: the profile's tier for `application/services/` is integration, and the service's only
outside is a port, faked from `tests/fakes/`.

### 6.3 Integration — `tests/modules/workflow/application/ports/test_files.py`

`test_the_fake` table, typed `port: Files = FakeFiles(...)`, one row per contract line of 5.2/5.5: names listed; a
missing folder and a file refuse listing (class and `str`); a file's text; a folder, a missing file, invalid UTF-8 and a
refused path raise (class and whole `str`); appending keeps bytes and adds exactly the text. Pattern:
`tests/modules/workflow/application/ports/test_repo_doc_reader.py`.

### 6.4 Unit — `tests/modules/workflow/adapters/test_disk_files.py` (real files under `tmp_path`)

- `test_the_names_in_a_folder_are_listed` (files and a subfolder, compared as a set).
- `test_listing_a_missing_folder_or_a_file_raises` (param: `FileNotFoundError`, `NotADirectoryError`).
- `test_a_file_is_read_as_utf8`.
- `test_reading_raises_what_the_file_system_says` (param: missing → `FileNotFoundError`,
  `"[Errno 2] No such file or directory: '<p>'"`; a folder → `IsADirectoryError`, `"[Errno 21] Is a directory: '<p>'"`;
  bytes `ff fe 00` → `UnicodeDecodeError`, `"'utf-8' codec can't decode byte 0xff in position 0: invalid start byte"`).
- `test_appending_keeps_every_byte_already_there` (a file holding `b"a\r\nb\xff"` gains exactly `"\n<marker>\n"`'s
  UTF-8 bytes; nothing re-encoded or re-terminated).
- `test_appending_to_a_missing_file_creates_it`.

### 6.5 Unit — `tests/kernel/logic/test_short_id.py`

Moved unchanged from `tests/modules/runs/application/logic/test_short_id.py` (import repointed).

### 6.6 Seam replay — `tests/modules/workflow/application/services/test_plan_check_replay.py` (integration)

Support `tests/modules/workflow/steps_recording.py` (model: `tests/modules/harness/launcher_recording.py`):
`RECORDING` (path to `steps.json`, read only), `Case` (frozen: `id`, `call`, `given`, `returned`, `raised`,
`observed`), `CASES`, `cases(*calls)` (a `pytest.param` per case, id = the case id without its `plan_check.` prefix),
and `expand(value, case, folder)` replacing `<case>` with `str(folder)` through lists, keys and values. Generic, so the
later step cards reuse it.

Each case runs on a fresh `FakeFiles` holding the folder `Path("/replay") / <case id>` and a fresh
`PlanCheckService` over it. `given.do` in order:

- `write {path, text}` → the file (parents become folders); `write_bytes {path, hex}` → `bytes.fromhex(hex)`;
  `mkdir path` → the folder and its parents.
- `capture {git: [..., "hash-object", path], name}` → the fake's bytes of `path` under `name`. The recorded masked
  hashes are compared by equality: for every two captured names, the bytes are equal iff their recorded tokens are.
- `call` with `args`: `{"$path": t}` → `Path(expand(t))`, `{"$join": parts}` → `"".join(parts)`,
  `{"$returned": n}` → the value call `n` returned; other values expanded. `matches_card`, `pick_plan`,
  `has_validated_plan` go to the logic functions, `find_validated_plan`, `mark_validated` to the service.
  `runner {inner: "read_file", answers: [{when_suffix, raise: {type, errno, message}}]}` → for that call only,
  `refused[p] = PermissionError(errno, message)` for every held file `p` whose path (`str(p)`) ends with `when_suffix`
  (the recorded suffix is a file name such as `a32af745.md`, not text).
- Each call's answer is checked against `returned[i]`: `{"returned": v}` equals `expand(v)`; `{"raised": {type,
  message}}` matches the class name and the whole `str()` (expanded).
- Then `observed.files` (each path's bytes decoded as UTF-8 equal the expanded text) and `observed.dirs` (sorted
  `list_names` equal the recorded list).

Tests:

- `test_every_recorded_plan_check_case_is_replayed`: the recording holds exactly 41 unique `plan_check` ids; every
  `given.do` entry is one of `write`, `write_bytes`, `mkdir`, `capture`, `call`; every `call` name is one of the five
  above. Fails when the recording changes.
- `test_a_plan_check_case_answers_what_am_recorded[<case>]`: parametrized over `cases("plan_check")`, all 41.

No case is expected to be `left`: every input a case uses (missing, file-as-folder, folder-as-file, invalid UTF-8,
refused read) is one `FakeFiles` produces with the real error text.

## 7. The maps

`docs/project/engine-test-map/test_plan_check.md`, layout of `docs/project/engine-test-map/README.md` and
`test_launcher.md`:

- `Source:` `am` at `74cc2a0`, `tests/steps/test_plan_check.py`. Card `b0619ec5`.
- `## Findings`, each ending with its closing:
  1. The real-file-system behaviour of the whole step (listing, strict reads, appends on disk) is proved in two halves:
     `DiskFiles` on real files (`tests/modules/workflow/adapters/test_disk_files.py`) and the service and replay over
     `FakeFiles`, whose error texts are pinned equal to the real ones (`test_files.py`). No single test runs the
     service on disk: the profile's services tier may not touch the file system and the adapters tier may not import
     services. Milestone 5 (the whole-run replay exercises it on disk).
  2. `am`'s `list=`/`read=` callable injection is replaced by the `Files` port; `am`'s
     `test_an_unreadable_plan_is_found_but_not_validated_and_says_why` injected `read=`, the reshaped test uses
     `FakeFiles.refused`. None, by design.
- `## Where each name went`: `VALIDATED_MARKER`, `matches_card`, `pick_plan`, `has_validated_plan` →
  `application/logic/plan_check.py`; `_card_short_id` → `card_short_id`; `_plans_dir` → `plans_directory`;
  `_resolved_plan_path` → `resolved_plan_path`; the append decision → `marker_suffix`; `DirLister`, `FileReader`,
  `list_dir`, `read_file` → the `Files` port and `DiskFiles`; `find_validated_plan`, `mark_validated` →
  `PlanCheckService`; `dag.short_id` → `unlit/kernel/logic/short_id.py`.
- `## Tests`: one row per `am` test function (41), columns `am test | verdict | unlit test | note`, verdicts per 6.1
  and 6.2 (`moved` for same-named, `reshaped` where the shape changed: driven through a public name instead of a
  private one, or over the fake instead of `tmp_path`); no `left` row. `## Added` lists the `added` tests of 6.1, 6.2.

`docs/project/engine-test-map/steps_seam_plan_check.md`, model `launcher_seam.md`: title, `Source:` (card `b0619ec5`,
`tests/scenario/recordings/seams/steps.json`, `am` at `74cc2a0`, format 1), how masks are undone (`<case>` →
`/replay/<id>`; `<sha:N>` compared by equality), `## Findings` (the fake-not-disk split, pointing to finding 1 of
`test_plan_check.md`; Milestone 5), `## Tests` with the abbreviation line (`` `R` is
`tests/modules/workflow/application/services/test_plan_check_replay.py` ``), the gate sentence naming
`R::test_every_recorded_plan_check_case_is_replayed` and the count 41, then one row per case in recording order:
`| <case id without prefix> | replayed | R::test_a_plan_check_case_answers_what_am_recorded[<id>] | <note> |`.

The README's milestone-4 section is story S7's (M4 l. 152); this card does not edit the README.

## 8. Out of scope

- Naming the step in the declared `TASK` workflow and its `when:` gate (S5, card "`TASK` and `INTEGRATE` as data").
- Any controller use case, contract type or `bootstrap/` wiring of `PlanCheckService` (S6).
- `Files` operations for `docs_commit` and `dispatch` (their cards add them).
- The plan hash (`docs_commit`'s card).
- The milestone-4 section of the map README (S7).

## 9. Review focus for the planner

Inputs the `am` tests do not pin, most likely to bite first; each needs a test in the owning task:

1. A plan listed then gone before the read (a race): `read_text` raises `FileNotFoundError`, so the result is
   `found: True, validated: False` with `could not read <path>: [Errno 2] ...`, never a crash. Service test over a fake
   whose listing names a file it does not hold.
2. `plans_dir` given as a `str` with a trailing `/`: the returned `path` is `os.path.join`'s (`/repo/plans/x.md`, one
   slash). Service test.
3. A plans folder that refuses listing (`PermissionError`) reads as "no plan" like a missing folder (`am`'s choice,
   kept). Service test with the fake raising it from `list_names`; the fake needs a `refused` entry honoured by
   `list_names` too.
4. A `plan_path` with surrounding whitespace (`"  docs/x.md  "`) is stripped before rooting: the marked file is
   `<worktree>/docs/x.md`. Logic table row.
5. `mark_validated` on a folder path raises `IsADirectoryError` and writes nothing. Service test.

## 10. Done when

- All files of section 3 exist where `xarch where` puts them; `short_id` lives only in `kernel/logic/`.
- The tests of section 6 pass, including all 41 replayed cases; both maps exist, every non-`left` row names a real
  test, every Findings entry ends with its closing.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green. If a guard blocks a shape above
  (for example `pass-through` on an adapter method, or `dead-code` on the service), stop and say so; do not work
  around it.

---

# The plan

## Where this plan departs from the spec's wording

Small layout choices, none a change of behaviour:

1. **`read_text` reads universal newlines.** `LocalFiles.read_text` (which the spec has `DiskFiles` call) uses `Path.read_text`, which turns `\r\n` and `\r` into `\n`, exactly as `am`'s `read_file` did. The `Files.read_text` contract says so, and `FakeFiles.read_text` translates the same way, so the fake still answers what the disk answers. Two added tests pin it (Review Focus 3).
2. **`FakeFiles` has two arranging methods, `write(path, data)` and `mkdir(folder)`.** The replay arranges a case step by step; both keep the rule "a file's or folder's parents count as folders" in one place. The constructor uses them.
3. **`expand(value, folder)` takes no `case`.** The `plan_check` cases use only the `<case>` mask, so the case is not needed; a later step card that needs another mask adds what it needs.
4. **`tests/modules/workflow/application/ports/test_files.py` holds three tables** (`test_the_fake_answers`, `test_the_fake_refuses`, `test_the_fake_appends`) rather than one `test_the_fake`: answers, raised errors and appended bytes do not share one shape, and a table body may not branch.
5. **One added service test beyond the spec's list**, `test_a_plan_with_windows_line_endings_keeps_them_and_gains_the_marker_line` (Review Focus 3); the spec's review-focus tests are named in Task 4.

## File structure

| Path | Change | Responsibility |
|---|---|---|
| `unlit/kernel/logic/short_id.py` | moved from `unlit/modules/runs/application/logic/short_id.py`, unchanged | a card id's eight-character short id |
| `tests/kernel/logic/test_short_id.py` | moved from `tests/modules/runs/application/logic/test_short_id.py`, import repointed | its unit tests |
| `unlit/modules/runs/application/logic/task_branch.py`, `.../stack_geometry.py`, `tests/modules/runs/application/logic/test_stack_geometry.py` | import repointed | |
| `docs/project/engine-test-map/test_dag.md` | rows 18, 32-34, 133-134 repointed | |
| `unlit/modules/workflow/application/logic/plan_check.py` | new | the step's pure rules |
| `tests/modules/workflow/application/logic/test_plan_check.py` | new | unit |
| `unlit/modules/workflow/application/ports/files.py` | new | the `Files` port |
| `tests/fakes/fake_files.py` | new | `FakeFiles` |
| `tests/modules/workflow/application/ports/test_files.py` | new | integration: the fake's contract |
| `unlit/infra/files.py` | two methods added: `folder_entries`, `append_bytes` | |
| `unlit/modules/workflow/adapters/disk_files.py` | new | `DiskFiles(Files)` over `LocalFiles` |
| `tests/modules/workflow/adapters/test_disk_files.py` | new | unit, real files under `tmp_path` |
| `tests/modules/workflow/application/services/__init__.py` | new, empty (`unlit/modules/workflow/application/services/__init__.py` already exists) | |
| `unlit/modules/workflow/application/services/plan_check_service.py` | new | `PlanCheckService` |
| `tests/modules/workflow/application/services/test_plan_check_service.py` | new | integration over `FakeFiles` |
| `docs/project/engine-test-map/test_plan_check.md` | new | map of `am`'s 41 tests |
| `tests/modules/workflow/steps_recording.py` | new | support: the steps recording as replays read it |
| `tests/modules/workflow/application/services/test_plan_check_replay.py` | new | integration: the 41 recorded cases |
| `docs/project/engine-test-map/steps_seam_plan_check.md` | new | map of the 41 cases |

### Task 1: Move `short_id` to `kernel/logic/`

**Files:**
- Move: `unlit/modules/runs/application/logic/short_id.py` → `unlit/kernel/logic/short_id.py` (content unchanged)
- Move: `tests/modules/runs/application/logic/test_short_id.py` → `tests/kernel/logic/test_short_id.py` (import repointed)
- Modify: `unlit/modules/runs/application/logic/task_branch.py:3`, `unlit/modules/runs/application/logic/stack_geometry.py:3`, `tests/modules/runs/application/logic/test_stack_geometry.py:5` (import repointed)
- Modify: `docs/project/engine-test-map/test_dag.md:18,32-34,133-134`

**Interfaces:**
- Consumes: nothing.
- Produces: `unlit.kernel.logic.short_id.short_id(card_id: object) -> str` (behaviour unchanged: the first eight hex characters of a 32-hex card id, dashes stripped, lowercased; anything else raises `ValueError(f"not a card id: {card_id!r}")`). Task 2 imports it from here.

- [ ] **Step 1: Move the test and point it at the new home**

```bash
git mv tests/modules/runs/application/logic/test_short_id.py tests/kernel/logic/test_short_id.py
sed -i 's/unlit\.modules\.runs\.application\.logic\.short_id/unlit.kernel.logic.short_id/' tests/kernel/logic/test_short_id.py
```

Its first import line is now:

```python
from unlit.kernel.logic.short_id import short_id
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest -q tests/kernel/logic/test_short_id.py`
Expected: FAIL, a collection error `ModuleNotFoundError: No module named 'unlit.kernel.logic.short_id'`.

- [ ] **Step 3: Move the rule and repoint its users**

```bash
uv run xarch where unlit/kernel/logic/short_id.py
git mv unlit/modules/runs/application/logic/short_id.py unlit/kernel/logic/short_id.py
sed -i 's/unlit\.modules\.runs\.application\.logic\.short_id/unlit.kernel.logic.short_id/' \
  unlit/modules/runs/application/logic/task_branch.py \
  unlit/modules/runs/application/logic/stack_geometry.py \
  tests/modules/runs/application/logic/test_stack_geometry.py
uv run ruff check --fix tests/modules/runs/application/logic/test_stack_geometry.py
```

The `ruff --fix` only re-sorts the imports of `test_stack_geometry.py`: the `unlit.kernel` line moves above the `unlit.modules.runs` lines. `task_branch.py` and `stack_geometry.py` are already sorted after the `sed`.

- [ ] **Step 4: Repoint the `test_dag.md` map**

```bash
sed -i 's#tests/modules/runs/application/logic/test_short_id.py#tests/kernel/logic/test_short_id.py#g' docs/project/engine-test-map/test_dag.md
```

Then, with the Edit tool, replace row 18 of `docs/project/engine-test-map/test_dag.md`:

```markdown
| `_HEX32`, `short_id` (42-52) | `unlit/modules/runs/application/logic/short_id.py` | one file per rule; `_HEX32` stays private |
```

with:

```markdown
| `_HEX32`, `short_id` (42-52) | `unlit/kernel/logic/short_id.py` | one file per rule; in `kernel/logic/` since `workflow` needs it too (card `b0619ec5`); `_HEX32` stays private |
```

- [ ] **Step 5: Check nothing names the old place**

Run: `grep -rn "runs.application.logic.short_id\|runs/application/logic/short_id" unlit tests docs/project`
Expected: no output.

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `tests/kernel/logic/test_short_id.py` collects its tests, and `tests/architecture/test_map_rows_name_real_tests.py` passes with the repointed `test_dag.md` rows.

- [ ] **Step 7: Commit**

```bash
git add -A unlit/kernel/logic/short_id.py unlit/modules/runs/application/logic tests/kernel/logic/test_short_id.py tests/modules/runs/application/logic docs/project/engine-test-map/test_dag.md
git commit -m "refactor(kernel): move short_id to kernel/logic, workflow needs it too"
```

### Task 2: The step's pure rules

**Files:**
- Create: `unlit/modules/workflow/application/logic/plan_check.py`
- Test: `tests/modules/workflow/application/logic/test_plan_check.py` (unit)

**Interfaces:**
- Consumes: `unlit.kernel.logic.short_id.short_id(card_id: object) -> str` (Task 1).
- Produces, all in `unlit.modules.workflow.application.logic.plan_check`:
  - `VALIDATED_MARKER: str = "<!-- task-pipeline: validated -->"`
  - `matches_card(filename: object, card: str) -> bool`
  - `pick_plan(filenames: object, card: str) -> str | None`
  - `card_short_id(card: object) -> str`
  - `plans_directory(plans_dir: object | None, repo_dir: object | None) -> str`
  - `has_validated_plan(result: object) -> bool`
  - `resolved_plan_path(plan_path: object, worktree: object | None) -> pathlib.Path`
  - `marker_suffix(text: str) -> str`

- [ ] **Step 1: Write the failing tests**

Run `uv run xarch where tests/modules/workflow/application/logic/test_plan_check.py` (unit tier), then create `tests/modules/workflow/application/logic/test_plan_check.py`:

```python
from pathlib import Path

import pytest

from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    card_short_id,
    has_validated_plan,
    marker_suffix,
    matches_card,
    pick_plan,
    plans_directory,
    resolved_plan_path,
)

CARD_UUID = "a32af745-0322-4a49-9dd9-44630af9632d"


def test_the_marker_is_the_exact_literal_validate_writes():
    assert VALIDATED_MARKER == "<!-- task-pipeline: validated -->"


def test_a_plan_matches_when_the_short_id_is_its_final_segment():
    assert matches_card("task-write-rows-a32af745.md", "a32af745") is True
    assert matches_card("task-a32af745.md", "a32af745") is True


def test_one_cards_plan_never_answers_for_another():
    assert matches_card("task-deadbeefa32af745.md", "a32af745") is False
    assert matches_card("deadbeefa32af745.md", "a32af745") is False
    assert matches_card("task-rows-a32af746.md", "a32af745") is False
    assert matches_card("task-rows-a32af745-old.md", "a32af745") is False


def test_only_md_files_match():
    assert matches_card("task-rows-a32af745.txt", "a32af745") is False
    assert matches_card("task-rows-a32af745", "a32af745") is False
    assert matches_card("task-rows-a32af745tmp", "a32af745") is False


def test_a_missing_or_non_string_filename_matches_nothing():
    assert matches_card(None, "a32af745") is False
    assert matches_card("", "a32af745") is False


def test_the_newest_matching_plan_wins():
    names = ["2026-01-task-rows-a32af745.md", "2026-08-task-rows-a32af745.md", "task-other-deadbeef.md"]

    assert pick_plan(names, "a32af745") == "2026-08-task-rows-a32af745.md"


def test_pick_plan_is_none_when_nothing_matches():
    assert pick_plan(["task-other-deadbeef.md"], "a32af745") is None
    assert pick_plan([], "a32af745") is None
    assert pick_plan(None, "a32af745") is None


def test_an_already_short_lowercase_id_passes_straight_through():
    assert card_short_id("a32af745") == "a32af745"


def test_a_full_uuid_resolves_through_short_id():
    assert card_short_id(CARD_UUID) == "a32af745"
    assert card_short_id(CARD_UUID.replace("-", "")) == "a32af745"
    assert card_short_id(CARD_UUID.upper()) == "a32af745"


def test_a_card_mapping_or_object_resolves_via_its_id_field():
    class Card:
        id = CARD_UUID

    assert card_short_id({"id": CARD_UUID}) == "a32af745"
    assert card_short_id(Card()) == "a32af745"


@pytest.mark.parametrize("card, message", [
    pytest.param("A32AF745", "not a card id: 'A32AF745'", id="an uppercase short id is refused"),
    pytest.param("42", "not a card id: '42'", id="a short digit string is refused"),
    pytest.param("zzzzzzzz", "not a card id: 'zzzzzzzz'", id="eight non-hex letters are refused"),
    pytest.param("", "not a card id: ''", id="an empty string is refused"),
    pytest.param("not-a-uuid", "not a card id: 'not-a-uuid'", id="a dashed word is refused"),
    pytest.param(None, "not a card id: None", id="none is refused"),
    pytest.param(42, "not a card id: None", id="an int has no id field and is refused as None"),
    pytest.param("a32af745\n", "not a card id: 'a32af745\\n'", id="a short id with a trailing newline is refused"),
    pytest.param({"title": "no id here"}, "not a card id: None", id="a mapping without an id is refused as None"),
])
def test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing(card, message):
    with pytest.raises(ValueError, match="not a card id") as raised:
        card_short_id(card)
    assert str(raised.value) == message


def test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins():
    assert plans_directory(None, "/abs/repo") == "/abs/repo/.claude/plans"
    assert plans_directory("/p", "/abs/repo") == "/p"
    assert plans_directory(Path("/p"), None) == "/p"


def test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run():
    with pytest.raises(ValueError, match="plans_dir") as raised:
        plans_directory(None, None)
    assert str(raised.value) == "plan_check.find_validated_plan needs plans_dir or repo_dir, got neither"


def test_the_gate_is_closed_for_anything_that_is_not_a_result_dict():
    assert has_validated_plan(None) is False
    assert has_validated_plan({}) is False
    assert has_validated_plan("found") is False
    assert has_validated_plan(object()) is False


@pytest.mark.parametrize("plan_path, worktree, path", [
    pytest.param("/abs/x.md", "/wt", Path("/abs/x.md"), id="an absolute path ignores the worktree"),
    pytest.param("/abs/x.md", None, Path("/abs/x.md"), id="an absolute path needs no worktree"),
    pytest.param("docs/x.md", "/wt", Path("/wt/docs/x.md"), id="a relative path is rooted at the worktree"),
    pytest.param("  docs/x.md  ", "/wt", Path("/wt/docs/x.md"), id="a plan path is stripped before it is rooted"),
    pytest.param("docs/x.md", "  /wt  ", Path("/wt/docs/x.md"), id="the worktree is stripped before it roots"),
    pytest.param(Path("docs/x.md"), Path("/wt"), Path("/wt/docs/x.md"), id="paths are read as their text"),
])
def test_the_plan_path_is_absolute_as_given_or_rooted_at_the_worktree(plan_path, worktree, path):
    assert resolved_plan_path(plan_path, worktree) == path


@pytest.mark.parametrize("text, suffix", [
    pytest.param("", f"{VALIDATED_MARKER}\n", id="an empty plan gains only the marker line"),
    pytest.param("# plan\n", f"{VALIDATED_MARKER}\n", id="a plan ending with a newline gains the marker line"),
    pytest.param("# plan", f"\n{VALIDATED_MARKER}\n", id="a plan with no trailing newline gains one before the marker"),
    pytest.param(f"quotes `{VALIDATED_MARKER}` in prose\n", "", id="a plan whose prose holds the marker gains nothing"),
])
def test_the_suffix_is_empty_for_a_marked_text_and_ends_every_other_with_the_marker_line(text, suffix):
    assert marker_suffix(text) == suffix
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_plan_check.py`
Expected: FAIL, a collection error `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.plan_check'`.

- [ ] **Step 3: Write the rules**

Run `uv run xarch where unlit/modules/workflow/application/logic/plan_check.py` (pure functions; `Path.resolve`/`absolute` are forbidden, `Path.is_absolute` and joining are not), then create `unlit/modules/workflow/application/logic/plan_check.py`:

```python
import re
from collections.abc import Mapping
from pathlib import Path

from unlit.kernel.logic.short_id import short_id

VALIDATED_MARKER = "<!-- task-pipeline: validated -->"
"""What Validate writes into a plan it has signed off. A plan holds it when its text contains it as a literal substring;
no pattern is matched."""

_MD = ".md"
_SHORT_ID = re.compile(r"[0-9a-f]{8}")


def matches_card(filename: object, card: str) -> bool:
    """Whether `filename` is a plan of the short id `card`: a name ending `.md` whose stem's last `-`-separated segment is
    `card`. `None` reads as `""`, anything else as `str(filename)`."""
    name = "" if filename is None else str(filename)
    if not name.endswith(_MD):
        return False
    return name[: -len(_MD)].split("-")[-1] == card


def pick_plan(filenames: object, card: str) -> str | None:
    """The lexicographically greatest name of `filenames` that `matches_card` holds for; `None` when none does or when
    `filenames` is `None`."""
    if filenames is None:
        return None
    hits = sorted(name for name in filenames if matches_card(name, card))
    return hits[-1] if hits else None


def card_short_id(card: object) -> str:
    """The card's eight-character short id. A `str` of exactly eight lowercase hex digits is returned as it is, any other
    `str` goes through `short_id`, a mapping's `id` key or any other object's `id` attribute goes through `short_id`;
    whatever `short_id` refuses raises its `ValueError("not a card id: <repr>")`."""
    if isinstance(card, str):
        if _SHORT_ID.fullmatch(card):
            return card
        return short_id(card)
    raw = card.get("id") if isinstance(card, Mapping) else getattr(card, "id", None)
    return short_id(raw)


def plans_directory(plans_dir: object | None, repo_dir: object | None) -> str:
    """The folder a card's plans are looked for in: `str(plans_dir)` when given, else `<repo_dir>/.claude/plans`; a
    `ValueError` when neither is given."""
    if plans_dir is not None:
        return str(plans_dir)
    if repo_dir is None:
        raise ValueError("plan_check.find_validated_plan needs plans_dir or repo_dir, got neither")
    return str(Path(repo_dir) / ".claude" / "plans")


def has_validated_plan(result: object) -> bool:
    """Whether `result` is a mapping whose `found` and `validated` are both truthy; false for anything else."""
    if not isinstance(result, Mapping):
        return False
    return bool(result.get("found")) and bool(result.get("validated"))


def resolved_plan_path(plan_path: object, worktree: object | None) -> Path:
    """The plan file to sign off: `plan_path` stripped of surrounding whitespace, as it is when absolute, else rooted at
    `worktree` stripped. A `ValueError` when `plan_path` is `None` or blank, or when it is relative and `worktree` is
    `None` or blank."""
    text = "" if plan_path is None else str(plan_path).strip()
    if text == "":
        raise ValueError(f"plan_check.mark_validated needs a plan_path, got {plan_path!r}")
    path = Path(text)
    if path.is_absolute():
        return path
    root = "" if worktree is None else str(worktree).strip()
    if root == "":
        raise ValueError(
            f"plan_check.mark_validated got the relative plan_path {text!r} and no worktree to root it at "
            f"(worktree={worktree!r})"
        )
    return Path(root) / path


def marker_suffix(text: str) -> str:
    """What to append to a plan holding `text` to sign it off: nothing when `text` already holds `VALIDATED_MARKER`,
    else the marker as a line of its own, preceded by a line break when `text` is not empty and does not end with one."""
    if VALIDATED_MARKER in text:
        return ""
    separator = "\n" if text and not text.endswith("\n") else ""
    return f"{separator}{VALIDATED_MARKER}\n"
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_plan_check.py`
Expected: PASS, `32 passed`.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/plan_check.py tests/modules/workflow/application/logic/test_plan_check.py
git commit -m "feat(workflow): the plan_check step's pure rules"
```

### Task 3: The `Files` port, its fake and its disk adapter

The port, its fake and its adapter land together: `xarch` reports a read port with no `Fake<Port>` (`stand-ins`) and a port no app file names (`dead-code`), so none of the three can land alone.

**Files:**
- Create: `unlit/modules/workflow/application/ports/files.py`
- Create: `tests/fakes/fake_files.py`
- Test: `tests/modules/workflow/application/ports/test_files.py` (integration: the fake's contract)
- Modify: `unlit/infra/files.py` (two methods added to `LocalFiles`, before `is_folder`)
- Create: `unlit/modules/workflow/adapters/disk_files.py`
- Test: `tests/modules/workflow/adapters/test_disk_files.py` (unit, real files under `tmp_path`)

**Interfaces:**
- Consumes: `unlit.infra.files.LocalFiles.read_text(path: Path) -> str | None` (existing: strict UTF-8 with universal newlines; `None` for a missing file; `IsADirectoryError`, other `OSError` and `UnicodeDecodeError` raise).
- Produces:
  - `unlit.modules.workflow.application.ports.files.Files` (Protocol): `list_names(self, folder: Path) -> list[str]`, `read_text(self, path: Path) -> str`, `append_text(self, path: Path, text: str) -> None`.
  - `tests.fakes.fake_files.FakeFiles(files: Mapping[Path, bytes | str] | None = None, folders: Iterable[Path] = (), refused: Mapping[Path, OSError] | None = None)` with public state `files: dict[Path, bytes]`, `folders: set[Path]`, `refused: dict[Path, OSError]`, `listed: list[Path]`, `read: list[Path]`, the three port methods, and `write(path: Path, data: bytes | str) -> None`, `mkdir(folder: Path) -> None`.
  - `LocalFiles.folder_entries(path: Path) -> list[Path]`, `LocalFiles.append_bytes(path: Path, data: bytes) -> None`.
  - `unlit.modules.workflow.adapters.disk_files.DiskFiles(files: LocalFiles)`, a `Files`.

- [ ] **Step 1: Write the fake's contract test**

Run `uv run xarch where tests/modules/workflow/application/ports/test_files.py` (integration tier, may import `tests/fakes/`), then create `tests/modules/workflow/application/ports/test_files.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from unlit.modules.workflow.application.ports.files import Files

PLANS = Path("/repo/plans")
PLAN = PLANS / "task-a32af745.md"
MARKER_LINE = "<!-- task-pipeline: validated -->\n"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(dict(files={PLAN: "# plan\n"}, folders=[PLANS / "old"]), lambda port: sorted(port.list_names(PLANS)),
                 ["old", "task-a32af745.md"], id="the files and folders in a folder are listed by name"),
    pytest.param(dict(folders=[PLANS]), lambda port: port.list_names(PLANS), [], id="an empty folder lists nothing"),
    pytest.param(dict(files={PLAN: "# plan\nü\n"}), lambda port: port.read_text(PLAN), "# plan\nü\n",
                 id="a file's text is read as utf-8"),
    pytest.param(dict(files={PLAN: b"a\r\nb\rc\n"}), lambda port: port.read_text(PLAN), "a\nb\nc\n",
                 id="a windows or old mac line ending is read as a newline"),
])
def test_the_fake_answers(given, when, then):
    port: Files = FakeFiles(**given)
    assert when(port) == then


@pytest.mark.parametrize("given, when, error, message", [
    pytest.param(dict(), lambda port: port.list_names(PLANS), FileNotFoundError,
                 "[Errno 2] No such file or directory: '/repo/plans'", id="a missing folder refuses listing"),
    pytest.param(dict(files={PLANS: "a file"}), lambda port: port.list_names(PLANS), NotADirectoryError,
                 "[Errno 20] Not a directory: '/repo/plans'", id="a file refuses listing"),
    pytest.param(dict(folders=[PLANS], refused={PLANS: PermissionError(13, "Permission denied", str(PLANS))}),
                 lambda port: port.list_names(PLANS), PermissionError, "[Errno 13] Permission denied: '/repo/plans'",
                 id="a refused folder refuses listing"),
    pytest.param(dict(folders=[PLANS]), lambda port: port.read_text(PLAN), FileNotFoundError,
                 "[Errno 2] No such file or directory: '/repo/plans/task-a32af745.md'", id="a missing file refuses reading"),
    pytest.param(dict(folders=[PLAN]), lambda port: port.read_text(PLAN), IsADirectoryError,
                 "[Errno 21] Is a directory: '/repo/plans/task-a32af745.md'", id="a folder refuses reading"),
    pytest.param(dict(files={PLAN: b"\xff\xfe\x00"}), lambda port: port.read_text(PLAN), UnicodeDecodeError,
                 "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte", id="bytes not utf-8 refuse reading"),
    pytest.param(dict(files={PLAN: "# plan"}, refused={PLAN: PermissionError(13, "EACCES: permission denied")}),
                 lambda port: port.read_text(PLAN), PermissionError, "[Errno 13] EACCES: permission denied",
                 id="a refused file refuses reading"),
    pytest.param(dict(folders=[PLAN]), lambda port: port.append_text(PLAN, MARKER_LINE), IsADirectoryError,
                 "[Errno 21] Is a directory: '/repo/plans/task-a32af745.md'", id="a folder refuses appending"),
    pytest.param(dict(), lambda port: port.append_text(PLAN, MARKER_LINE), FileNotFoundError,
                 "[Errno 2] No such file or directory: '/repo/plans/task-a32af745.md'", id="a missing folder refuses appending"),
])
def test_the_fake_refuses(given, when, error, message):
    port: Files = FakeFiles(**given)
    with pytest.raises(error) as raised:
        when(port)
    assert (type(raised.value), str(raised.value)) == (error, message)


@pytest.mark.parametrize("given, then", [
    pytest.param(dict(files={PLAN: b"a\r\nb\xff"}), b"a\r\nb\xff\n" + MARKER_LINE.encode("utf-8"),
                 id="appending keeps every byte already there"),
    pytest.param(dict(folders=[PLANS]), b"\n" + MARKER_LINE.encode("utf-8"), id="appending to a missing file creates it"),
])
def test_the_fake_appends(given, then):
    fake = FakeFiles(**given)
    port: Files = fake
    port.append_text(PLAN, "\n" + MARKER_LINE)
    assert fake.files[PLAN] == then
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_files.py`
Expected: FAIL, a collection error `ModuleNotFoundError: No module named 'tests.fakes.fake_files'`.

- [ ] **Step 3: Write the port**

Run `uv run xarch where unlit/modules/workflow/application/ports/files.py`, then create `unlit/modules/workflow/application/ports/files.py`:

```python
from pathlib import Path
from typing import Protocol


class Files(Protocol):
    """Where the workflow's steps list folders and read and append files."""

    def list_names(self, folder: Path) -> list[str]:
        """The names of the entries, files and folders, in `folder`, in no promised order. An `OSError` when they cannot
        be listed: `FileNotFoundError` for a missing folder, `NotADirectoryError` for a file, `PermissionError` for a
        refused one."""
        ...

    def read_text(self, path: Path) -> str:
        """The whole text of the file at `path`, decoded as strict UTF-8. Raises `FileNotFoundError` for a missing path,
        `IsADirectoryError` for a folder, any other `OSError` reading it and `UnicodeDecodeError` for bytes that are not
        UTF-8, each with the message the file system gives, such as `[Errno 2] No such file or directory: '<path>'`."""
        ...

    def append_text(self, path: Path, text: str) -> None:
        """Append `text` to the file at `path`, encoded as UTF-8 byte for byte, keeping every byte already there. A
        missing file is created; a missing folder is not (`FileNotFoundError`), and a folder at `path` raises
        `IsADirectoryError`."""
        ...
```

- [ ] **Step 4: Write the fake**

Run `uv run xarch where tests/fakes/fake_files.py`, then create `tests/fakes/fake_files.py`. Its error texts are the real file system's (pinned again on disk in Step 7), and `read_text` translates newlines as the disk adapter does:

```python
from collections.abc import Iterable, Mapping
from pathlib import Path


class FakeFiles:
    def __init__(
        self,
        files: Mapping[Path, bytes | str] | None = None,
        folders: Iterable[Path] = (),
        refused: Mapping[Path, OSError] | None = None,
    ) -> None:
        self.files: dict[Path, bytes] = {}
        self.folders: set[Path] = set()
        self.refused: dict[Path, OSError] = dict(refused or {})
        self.listed: list[Path] = []
        self.read: list[Path] = []
        for folder in folders:
            self.mkdir(folder)
        for path, data in (files or {}).items():
            self.write(path, data)

    def write(self, path: Path, data: bytes | str) -> None:
        self.files[path] = data.encode("utf-8") if isinstance(data, str) else bytes(data)
        self.mkdir(path.parent)

    def mkdir(self, folder: Path) -> None:
        self.folders.update({folder, *folder.parents})

    def list_names(self, folder: Path) -> list[str]:
        self.listed.append(folder)
        if folder in self.refused:
            raise self.refused[folder]
        if folder in self.files:
            raise NotADirectoryError(20, "Not a directory", str(folder))
        if folder not in self.folders:
            raise FileNotFoundError(2, "No such file or directory", str(folder))
        return sorted(path.name for path in {*self.files, *self.folders} if path.parent == folder and path != folder)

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
        if path in self.folders:
            raise IsADirectoryError(21, "Is a directory", str(path))
        if path.parent not in self.folders:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        self.files[path] = self.files.get(path, b"") + text.encode("utf-8")
```

- [ ] **Step 5: Run the fake's test to see it pass**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_files.py`
Expected: PASS, `15 passed`.

- [ ] **Step 6: Write the adapter's test**

Run `uv run xarch where tests/modules/workflow/adapters/test_disk_files.py` (unit tier), then create `tests/modules/workflow/adapters/test_disk_files.py`. It expects the same texts as the fake's test, on real files:

```python
import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.disk_files import DiskFiles

MARKER_LINE = "<!-- task-pipeline: validated -->\n"


def disk() -> DiskFiles:
    return DiskFiles(LocalFiles())


def test_the_names_in_a_folder_are_listed(tmp_path):
    (tmp_path / "task-a32af745.md").write_text("# plan\n", encoding="utf-8")
    (tmp_path / "old").mkdir()

    assert set(disk().list_names(tmp_path)) == {"task-a32af745.md", "old"}


@pytest.mark.parametrize("make, error, message", [
    pytest.param(lambda folder: None, FileNotFoundError, "[Errno 2] No such file or directory: '{}'",
                 id="a missing folder raises file not found"),
    pytest.param(lambda folder: folder.write_text("a file", encoding="utf-8"), NotADirectoryError,
                 "[Errno 20] Not a directory: '{}'", id="a file raises not a directory"),
])
def test_listing_a_missing_folder_or_a_file_raises(tmp_path, make, error, message):
    folder = tmp_path / "plans"
    make(folder)

    with pytest.raises(error) as raised:
        disk().list_names(folder)

    assert (type(raised.value), str(raised.value)) == (error, message.format(folder))


def test_a_file_is_read_as_utf8(tmp_path):
    plan = tmp_path / "task-a32af745.md"
    plan.write_bytes("# plan\nü\n".encode())

    assert disk().read_text(plan) == "# plan\nü\n"


def test_a_windows_or_old_mac_line_ending_is_read_as_a_newline(tmp_path):
    plan = tmp_path / "task-a32af745.md"
    plan.write_bytes(b"a\r\nb\rc\n")

    assert disk().read_text(plan) == "a\nb\nc\n"


@pytest.mark.parametrize("make, error, message", [
    pytest.param(lambda path: None, FileNotFoundError, "[Errno 2] No such file or directory: '{}'",
                 id="a missing file raises file not found"),
    pytest.param(lambda path: path.mkdir(), IsADirectoryError, "[Errno 21] Is a directory: '{}'",
                 id="a folder raises is a directory"),
    pytest.param(lambda path: path.write_bytes(b"\xff\xfe\x00"), UnicodeDecodeError,
                 "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte", id="bytes not utf-8 raise a decode error"),
])
def test_reading_raises_what_the_file_system_says(tmp_path, make, error, message):
    path = tmp_path / "task-a32af745.md"
    make(path)

    with pytest.raises(error) as raised:
        disk().read_text(path)

    assert (type(raised.value), str(raised.value)) == (error, message.format(path))


def test_appending_keeps_every_byte_already_there(tmp_path):
    plan = tmp_path / "task-a32af745.md"
    plan.write_bytes(b"a\r\nb\xff")

    disk().append_text(plan, "\n" + MARKER_LINE)

    assert plan.read_bytes() == b"a\r\nb\xff\n" + MARKER_LINE.encode("utf-8")


def test_appending_to_a_missing_file_creates_it(tmp_path):
    plan = tmp_path / "task-a32af745.md"

    disk().append_text(plan, MARKER_LINE)

    assert plan.read_bytes() == MARKER_LINE.encode("utf-8")
```

- [ ] **Step 7: Run it to see it fail**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_disk_files.py`
Expected: FAIL, a collection error `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.disk_files'`.

- [ ] **Step 8: Add the two `LocalFiles` methods**

In `unlit/infra/files.py`, insert these two methods into `class LocalFiles`, directly before `def is_folder(self, path: Path) -> bool:` (no new import is needed: `Path` is imported already):

```python
    def folder_entries(self, path: Path) -> list[Path]:
        """The entries of the folder at `path`, in no promised order; an `OSError` raises as it is."""
        return list(path.iterdir())

    def append_bytes(self, path: Path, data: bytes) -> None:
        """Append `data` to the file at `path`, created when missing; an `OSError` raises as it is."""
        with path.open("ab") as handle:
            handle.write(data)
```

- [ ] **Step 9: Write the adapter**

Run `uv run xarch where unlit/modules/workflow/adapters/disk_files.py`, then create `unlit/modules/workflow/adapters/disk_files.py`. Each method translates (names out of paths; `None` into the real `FileNotFoundError`; text into UTF-8 bytes), so none is a pass-through:

```python
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.application.ports.files import Files


class DiskFiles(Files):
    """The workflow's files on the local file system."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def list_names(self, folder: Path) -> list[str]:
        """The name of each entry of `folder`; the `OSError` listing it raised, as it is."""
        return [entry.name for entry in self._files.folder_entries(folder)]

    def read_text(self, path: Path) -> str:
        """The file's text as strict UTF-8; `FileNotFoundError(2, "No such file or directory", str(path))` when it is
        missing, and any other `OSError` or `UnicodeDecodeError` reading it as it is."""
        text = self._files.read_text(path)
        if text is None:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return text

    def append_text(self, path: Path, text: str) -> None:
        """`text`'s UTF-8 bytes appended to the file; the `OSError` appending raised, as it is."""
        self._files.append_bytes(path, text.encode("utf-8"))
```

- [ ] **Step 10: Run the adapter's test to see it pass**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_disk_files.py tests/modules/workflow/application/ports/test_files.py`
Expected: PASS, `25 passed`.

- [ ] **Step 11: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch check --strict` prints `OK: no violations` and no `weak` or `strict:` line (a `pass-through` finding on a `DiskFiles` method, or a `stand-ins` or `dead-code` one, means stop and report it, not work around it).

- [ ] **Step 12: Commit**

```bash
git add unlit/modules/workflow/application/ports/files.py tests/fakes/fake_files.py tests/modules/workflow/application/ports/test_files.py unlit/infra/files.py unlit/modules/workflow/adapters/disk_files.py tests/modules/workflow/adapters/test_disk_files.py
git commit -m "feat(workflow): the Files port, its fake and its disk adapter"
```

### Task 4: `PlanCheckService` and the map of `am`'s tests

**Files:**
- Create: `tests/modules/workflow/application/services/__init__.py` (empty)
- Create: `unlit/modules/workflow/application/services/plan_check_service.py`
- Test: `tests/modules/workflow/application/services/test_plan_check_service.py` (integration, over `FakeFiles`)
- Create: `docs/project/engine-test-map/test_plan_check.md`

**Interfaces:**
- Consumes: from Task 2 `VALIDATED_MARKER`, `card_short_id`, `marker_suffix`, `pick_plan`, `plans_directory`, `resolved_plan_path`, `has_validated_plan`; from Task 3 `Files`, `FakeFiles` (with `files`, `folders`, `refused`, `listed`, `read`).
- Produces: `unlit.modules.workflow.application.services.plan_check_service.PlanCheckService(files: Files)` with
  - `find_validated_plan(self, card: object, plans_dir: object | None = None, *, repo_dir: object | None = None) -> dict[str, object]`
  - `mark_validated(self, plan_path: object, worktree: object | None = None) -> dict[str, object]`

- [ ] **Step 1: Create the test package file**

```bash
uv run xarch where unlit/modules/workflow/application/services/plan_check_service.py
uv run xarch where tests/modules/workflow/application/services/test_plan_check_service.py
mkdir -p unlit/modules/workflow/application/services tests/modules/workflow/application/services
touch tests/modules/workflow/application/services/__init__.py
```

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/application/services/test_plan_check_service.py`. Root `/repo`, no real file system; every error text is the whole one:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from unlit.modules.workflow.application.logic.plan_check import VALIDATED_MARKER, has_validated_plan
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService

ROOT = Path("/repo")
PLANS = ROOT / ".claude" / "plans"
PLAN = ROOT / "task-rows-a32af745.md"
CARD_UUID = "a32af745-0322-4a49-9dd9-44630af9632d"
NOT_FOUND = {"found": False, "path": "", "validated": False}


def plans(held: dict[str, bytes | str] | None = None) -> FakeFiles:
    return FakeFiles({PLANS / name: body for name, body in (held or {}).items()}, folders=[PLANS])


def test_a_missing_plans_directory_is_a_normal_answer_not_a_failure():
    assert PlanCheckService(FakeFiles(folders=[ROOT])).find_validated_plan("a32af745", repo_dir=ROOT) == NOT_FOUND


def test_a_listable_directory_with_no_matching_plan_finds_nothing():
    files = plans({"task-rows-deadbeef.md": "# plan"})

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == NOT_FOUND


def test_validated_only_when_the_marker_is_literally_present():
    service = PlanCheckService(plans({
        "task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}\nsteps",
        "task-rows-deadbeef.md": "# plan\nno marker",
    }))

    assert service.find_validated_plan("a32af745", PLANS) == {
        "found": True, "path": "/repo/.claude/plans/task-rows-a32af745.md", "validated": True,
    }
    assert service.find_validated_plan("deadbeef", PLANS) == {
        "found": True, "path": "/repo/.claude/plans/task-rows-deadbeef.md", "validated": False,
    }


def test_a_plan_that_merely_discusses_the_marker_still_counts():
    files = plans({"task-rows-a32af745.md": f"explains that {VALIDATED_MARKER} means signed off"})

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS)["validated"] is True


def test_a_near_miss_marker_is_not_validated():
    files = plans({"task-rows-a32af745.md": (
        "<!-- task-pipeline: Validated -->\n<!--task-pipeline: validated-->\n<!-- task_pipeline: validated -->\n"
    )})

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS)["validated"] is False


def test_the_newest_plan_on_disk_decides():
    files = plans({
        "2026-01-task-rows-a32af745.md": f"# old\n{VALIDATED_MARKER}",
        "2026-08-task-rows-a32af745.md": "# re-planned, not yet signed off",
    })

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == {
        "found": True, "path": "/repo/.claude/plans/2026-08-task-rows-a32af745.md", "validated": False,
    }


def test_the_card_may_arrive_as_a_uuid_or_a_mapping():
    service = PlanCheckService(plans({"task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}"}))

    assert service.find_validated_plan(CARD_UUID, PLANS)["validated"] is True
    assert service.find_validated_plan({"id": CARD_UUID}, PLANS)["validated"] is True


def test_the_repo_dir_default_finds_the_plans_under_dot_claude():
    files = plans({"task-rows-a32af745.md": f"{VALIDATED_MARKER}\n"})

    assert PlanCheckService(files).find_validated_plan("a32af745", repo_dir=ROOT) == {
        "found": True, "path": "/repo/.claude/plans/task-rows-a32af745.md", "validated": True,
    }


def test_an_unreadable_plan_is_found_but_not_validated_and_says_why():
    files = plans({"task-rows-a32af745.md": "# plan"})
    files.refused[PLANS / "task-rows-a32af745.md"] = PermissionError(13, "EACCES: permission denied")

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == {
        "found": True,
        "path": "/repo/.claude/plans/task-rows-a32af745.md",
        "validated": False,
        "error": "could not read /repo/.claude/plans/task-rows-a32af745.md: [Errno 13] EACCES: permission denied",
    }


def test_a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash():
    files = plans({"task-rows-a32af745.md": b"\xff\xfe\x00plan"})

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == {
        "found": True,
        "path": "/repo/.claude/plans/task-rows-a32af745.md",
        "validated": False,
        "error": "could not read /repo/.claude/plans/task-rows-a32af745.md: "
                 "'utf-8' codec can't decode byte 0xff in position 0: invalid start byte",
    }


def test_a_directory_named_like_a_plan_is_unreadable_not_a_crash():
    files = FakeFiles(folders=[PLANS / "task-rows-a32af745.md"])

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == {
        "found": True,
        "path": "/repo/.claude/plans/task-rows-a32af745.md",
        "validated": False,
        "error": "could not read /repo/.claude/plans/task-rows-a32af745.md: "
                 "[Errno 21] Is a directory: '/repo/.claude/plans/task-rows-a32af745.md'",
    }


def test_a_plans_dir_that_is_a_file_reports_no_plan():
    files = FakeFiles({ROOT / "plans": "this is a file"})

    assert PlanCheckService(files).find_validated_plan("a32af745", ROOT / "plans") == NOT_FOUND


def test_a_successful_read_carries_no_error_key():
    files = plans({"task-rows-a32af745.md": VALIDATED_MARKER})

    assert "error" not in PlanCheckService(files).find_validated_plan("a32af745", PLANS)


def test_the_gate_wants_both_found_and_validated():
    service = PlanCheckService(plans({
        "task-rows-a32af745.md": f"# plan\n{VALIDATED_MARKER}",
        "task-rows-deadbeef.md": "# plan\nno marker",
    }))

    assert has_validated_plan(service.find_validated_plan("a32af745", PLANS)) is True
    assert has_validated_plan(service.find_validated_plan("deadbeef", PLANS)) is False
    assert has_validated_plan(service.find_validated_plan("cafed00d", PLANS)) is False


def test_the_gate_is_closed_for_an_unreadable_plan():
    files = plans({"task-rows-a32af745.md": VALIDATED_MARKER})
    files.refused[PLANS / "task-rows-a32af745.md"] = PermissionError(13, "EACCES: permission denied")

    assert has_validated_plan(PlanCheckService(files).find_validated_plan("a32af745", PLANS)) is False


@pytest.mark.parametrize("card, plans_dir, message", [
    pytest.param("A32AF745", PLANS, "not a card id: 'A32AF745'", id="a bad card id raises before any listing"),
    pytest.param("a32af745", None, "plan_check.find_validated_plan needs plans_dir or repo_dir, got neither",
                 id="no folder raises before any listing"),
])
def test_a_bad_card_id_or_no_folder_raises_before_any_folder_is_listed(card, plans_dir, message):
    files = plans({"task-rows-a32af745.md": VALIDATED_MARKER})

    with pytest.raises(ValueError, match="not a card id|needs plans_dir") as raised:
        PlanCheckService(files).find_validated_plan(card, plans_dir)

    assert (str(raised.value), files.listed, files.read) == (message, [], [])


def test_a_plan_gone_between_the_listing_and_the_read_is_unreadable_not_a_crash():
    plan = PLANS / "task-rows-a32af745.md"
    files = plans({"task-rows-a32af745.md": "# plan"})
    files.refused[plan] = FileNotFoundError(2, "No such file or directory", str(plan))

    assert PlanCheckService(files).find_validated_plan("a32af745", PLANS) == {
        "found": True,
        "path": "/repo/.claude/plans/task-rows-a32af745.md",
        "validated": False,
        "error": "could not read /repo/.claude/plans/task-rows-a32af745.md: "
                 "[Errno 2] No such file or directory: '/repo/.claude/plans/task-rows-a32af745.md'",
    }


def test_a_plans_dir_with_a_trailing_slash_gives_a_path_with_one_slash():
    files = plans({"task-rows-a32af745.md": VALIDATED_MARKER})

    assert PlanCheckService(files).find_validated_plan("a32af745", "/repo/.claude/plans/") == {
        "found": True, "path": "/repo/.claude/plans/task-rows-a32af745.md", "validated": True,
    }


def test_a_plans_folder_that_refuses_listing_reports_no_plan():
    files = plans({"task-rows-a32af745.md": VALIDATED_MARKER})
    files.refused[PLANS] = PermissionError(13, "Permission denied", str(PLANS))

    assert (PlanCheckService(files).find_validated_plan("a32af745", PLANS), files.read) == (NOT_FOUND, [])


def test_marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line():
    files = FakeFiles({PLAN: "# plan\n\nstep one\n"})

    got = PlanCheckService(files).mark_validated(PLAN)

    assert got == {"path": "/repo/task-rows-a32af745.md", "appended": True}
    assert files.files[PLAN] == f"# plan\n\nstep one\n{VALIDATED_MARKER}\n".encode()


def test_marking_a_plan_twice_leaves_the_bytes_identical():
    files = FakeFiles({PLAN: "# plan\n"})
    service = PlanCheckService(files)
    service.mark_validated(PLAN)
    before = files.files[PLAN]

    got = service.mark_validated(PLAN)

    assert got == {"path": "/repo/task-rows-a32af745.md", "appended": False}
    assert files.files[PLAN] == before == f"# plan\n{VALIDATED_MARKER}\n".encode()


def test_a_plan_with_no_trailing_newline_gains_one_before_the_marker():
    files = FakeFiles({PLAN: "# plan\nlast line with no newline"})

    PlanCheckService(files).mark_validated(PLAN)

    assert files.files[PLAN] == f"# plan\nlast line with no newline\n{VALIDATED_MARKER}\n".encode()


def test_a_marked_plan_reads_back_as_validated_through_find_validated_plan():
    files = plans({"2026-09-task-rows-a32af745.md": "# plan\n"})
    service = PlanCheckService(files)

    service.mark_validated(PLANS / "2026-09-task-rows-a32af745.md")

    assert service.find_validated_plan("a32af745", PLANS) == {
        "found": True, "path": "/repo/.claude/plans/2026-09-task-rows-a32af745.md", "validated": True,
    }


def test_a_relative_plan_path_is_rooted_at_the_worktree():
    worktree = ROOT / "worktree"
    plan = worktree / "docs" / "superpowers" / "plans" / "task-rows-a32af745.md"
    files = FakeFiles({plan: "# plan\n", PLAN: "# decoy\n"})

    got = PlanCheckService(files).mark_validated("docs/superpowers/plans/task-rows-a32af745.md", worktree)

    assert got == {"path": "/repo/worktree/docs/superpowers/plans/task-rows-a32af745.md", "appended": True}
    assert files.files == {plan: f"# plan\n{VALIDATED_MARKER}\n".encode(), PLAN: b"# decoy\n"}


@pytest.mark.parametrize("worktree", [
    pytest.param(None, id="no worktree"),
    pytest.param("", id="an empty worktree"),
    pytest.param("   ", id="a blank worktree"),
])
def test_a_relative_plan_path_without_a_worktree_is_a_caller_bug(worktree):
    files = FakeFiles({PLAN: "# plan\n"})

    with pytest.raises(ValueError, match="worktree") as raised:
        PlanCheckService(files).mark_validated("docs/superpowers/plans/x.md", worktree)

    assert str(raised.value) == (
        "plan_check.mark_validated got the relative plan_path 'docs/superpowers/plans/x.md' and no worktree to root it "
        f"at (worktree={worktree!r})"
    )
    assert (files.files, files.read) == ({PLAN: b"# plan\n"}, [])


def test_a_missing_plan_file_is_not_swallowed():
    files = FakeFiles(folders=[ROOT])

    with pytest.raises(FileNotFoundError) as raised:
        PlanCheckService(files).mark_validated(ROOT / "nothing-here-a32af745.md")

    assert str(raised.value) == "[Errno 2] No such file or directory: '/repo/nothing-here-a32af745.md'"
    assert files.files == {}


def test_a_plan_whose_prose_mentions_the_marker_is_left_untouched():
    body = f"# plan\n\nValidate appends `{VALIDATED_MARKER}` here.\n\nstep one\n".encode()
    files = FakeFiles({PLAN: body})

    got = PlanCheckService(files).mark_validated(PLAN)

    assert (got, files.files[PLAN]) == ({"path": "/repo/task-rows-a32af745.md", "appended": False}, body)


def test_an_empty_plan_becomes_exactly_the_marker_line():
    files = FakeFiles({PLAN: ""})

    got = PlanCheckService(files).mark_validated(PLAN)

    assert (got, files.files[PLAN]) == ({"path": "/repo/task-rows-a32af745.md", "appended": True}, f"{VALIDATED_MARKER}\n".encode())


def test_a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched():
    files = FakeFiles({PLAN: b"# plan\n\xff\xfe not utf-8\n"})

    with pytest.raises(UnicodeDecodeError) as raised:
        PlanCheckService(files).mark_validated(PLAN)

    assert str(raised.value) == "'utf-8' codec can't decode byte 0xff in position 7: invalid start byte"
    assert files.files[PLAN] == b"# plan\n\xff\xfe not utf-8\n"


def test_an_absolute_plan_path_ignores_the_worktree():
    files = FakeFiles({PLAN: "# plan\n"}, folders=[ROOT / "elsewhere"])

    got = PlanCheckService(files).mark_validated(PLAN, ROOT / "elsewhere")

    assert (got, files.files[PLAN]) == ({"path": "/repo/task-rows-a32af745.md", "appended": True}, f"# plan\n{VALIDATED_MARKER}\n".encode())


@pytest.mark.parametrize("plan_path", [
    pytest.param(None, id="no plan path"),
    pytest.param("", id="an empty plan path"),
    pytest.param("   ", id="a blank plan path"),
])
def test_an_empty_plan_path_is_a_caller_bug(plan_path):
    files = FakeFiles(folders=[ROOT])

    with pytest.raises(ValueError, match="needs a plan_path") as raised:
        PlanCheckService(files).mark_validated(plan_path, ROOT)

    assert str(raised.value) == f"plan_check.mark_validated needs a plan_path, got {plan_path!r}"
    assert (files.files, files.listed, files.read) == ({}, [], [])


def test_marking_a_folder_raises_and_writes_nothing():
    folder = ROOT / "docs" / "x.md"
    files = FakeFiles(folders=[folder])

    with pytest.raises(IsADirectoryError) as raised:
        PlanCheckService(files).mark_validated(folder)

    assert str(raised.value) == "[Errno 21] Is a directory: '/repo/docs/x.md'"
    assert files.files == {}


def test_a_plan_with_windows_line_endings_keeps_them_and_gains_the_marker_line():
    files = FakeFiles({PLAN: b"# plan\r\nstep one\r\n"})

    got = PlanCheckService(files).mark_validated(PLAN)

    assert (got, files.files[PLAN]) == (
        {"path": "/repo/task-rows-a32af745.md", "appended": True}, b"# plan\r\nstep one\r\n" + f"{VALIDATED_MARKER}\n".encode()
    )
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_plan_check_service.py`
Expected: FAIL, a collection error `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.services.plan_check_service'`.

- [ ] **Step 4: Write the service**

Create `unlit/modules/workflow/application/services/plan_check_service.py`:

```python
import os
from pathlib import Path

from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    card_short_id,
    marker_suffix,
    pick_plan,
    plans_directory,
    resolved_plan_path,
)
from unlit.modules.workflow.application.ports.files import Files


class PlanCheckService:
    """Whether a card already has a plan that Validate signed off, and signing a plan off."""

    def __init__(self, files: Files) -> None:
        self._files = files

    def find_validated_plan(
        self, card: object, plans_dir: object | None = None, *, repo_dir: object | None = None
    ) -> dict[str, object]:
        """The card's newest plan and whether it holds `VALIDATED_MARKER`.

        A bad card id, or neither `plans_dir` nor `repo_dir`, raises `ValueError` before any folder is listed. A folder
        that cannot be listed, or holds no plan of the card, gives `{"found": False, "path": "", "validated": False}`.
        A plan that cannot be read gives `found` true, `validated` false and an `error` naming the path and why;
        otherwise `{"found": True, "path": <path>, "validated": <marker held>}`, with no `error` key.
        """
        short = card_short_id(card)
        directory = plans_directory(plans_dir, repo_dir)
        try:
            names = self._files.list_names(Path(directory))
        except OSError:
            return {"found": False, "path": "", "validated": False}
        name = pick_plan(names, short)
        if name is None:
            return {"found": False, "path": "", "validated": False}
        path = os.path.join(directory, name)
        try:
            text = self._files.read_text(Path(path))
        except (OSError, UnicodeDecodeError) as error:
            return {"found": True, "path": path, "validated": False, "error": f"could not read {path}: {error}"}
        return {"found": True, "path": path, "validated": VALIDATED_MARKER in text}

    def mark_validated(self, plan_path: object, worktree: object | None = None) -> dict[str, object]:
        """Append `VALIDATED_MARKER` as the plan's last line unless it already holds it: `{"path": <path>, "appended":
        <whether anything was written>}`; a plan already holding it keeps its bytes.

        A blank `plan_path`, or a relative one with a blank `worktree`, raises `ValueError` before anything is read;
        any error reading the plan, `UnicodeDecodeError` included, reaches the caller and nothing is written.
        """
        path = resolved_plan_path(plan_path, worktree)
        suffix = marker_suffix(self._files.read_text(path))
        if suffix == "":
            return {"path": str(path), "appended": False}
        self._files.append_text(path, suffix)
        return {"path": str(path), "appended": True}
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_plan_check_service.py`
Expected: PASS, `38 passed`.

- [ ] **Step 6: Write the map of `am`'s tests**

Create `docs/project/engine-test-map/test_plan_check.md` (41 rows in the `Tests` table, one per `am` test, with `am`'s line numbers; no `left` row):

```markdown
# Test map: `am` `tests/steps/test_plan_check.py`

Source: `am` at `74cc2a0`, `tests/steps/test_plan_check.py`, which tests `src/agent_manager/steps/plan_check.py`. Card
`b0619ec5`.

## Findings

1. **The step on a real file system is proved in two halves.** `DiskFiles` is proved on real files under `tmp_path`
   (`tests/modules/workflow/adapters/test_disk_files.py`), and `PlanCheckService` and the replay of the recording over
   `FakeFiles`, whose error texts and newline reading are pinned equal to the real ones
   (`tests/modules/workflow/application/ports/test_files.py`). No single test runs the service on disk: the services
   tier may not touch the file system and the adapters tier may not import services. Milestone 5 (the whole-run replay
   exercises it on disk).
2. **The port replaces the callables.** `am`'s `list=` and `read=` parameters and its `list_dir` and `read_file`
   defaults are replaced by the `Files` port; `am`'s `test_an_unreadable_plan_is_found_but_not_validated_and_says_why`
   and `test_the_gate_is_closed_for_an_unreadable_plan` injected `read=`, and their reshaped tests put the error in
   `FakeFiles.refused`. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `VALIDATED_MARKER`, `matches_card`, `pick_plan`, `has_validated_plan` | `unlit/modules/workflow/application/logic/plan_check.py` |
| `_MD`, `_SHORT_ID` | private constants of `application/logic/plan_check.py` |
| `_card_short_id` | `card_short_id` in `application/logic/plan_check.py`, public so its tests need no private name |
| `_plans_dir` | `plans_directory` in `application/logic/plan_check.py` |
| `_resolved_plan_path` | `resolved_plan_path` in `application/logic/plan_check.py` |
| the append decision of `mark_validated` | `marker_suffix` in `application/logic/plan_check.py` |
| `DirLister`, `FileReader`, `list_dir`, `read_file` | the port `Files` (`unlit/modules/workflow/application/ports/files.py`) and its adapter `DiskFiles` (`unlit/modules/workflow/adapters/disk_files.py`), over `LocalFiles.folder_entries`, `LocalFiles.read_text` and `LocalFiles.append_bytes` in `unlit/infra/files.py` |
| `find_validated_plan`, `mark_validated` | `PlanCheckService(files).find_validated_plan` and `.mark_validated` in `unlit/modules/workflow/application/services/plan_check_service.py`; the `list=` and `read=` parameters are gone (Finding 2) |
| `dag.short_id` | `unlit/kernel/logic/short_id.py`, moved from `runs`, which needs it too |
| `tests/steps/test_plan_check.py`: `CARD_UUID` | `CARD_UUID` in `U` and in `S` |
| `tests/steps/test_plan_check.py`: `_plans`, `_plan_file` | `plans(...)` in `S`, a `FakeFiles` holding `/repo/.claude/plans`; a `FakeFiles` holding the one plan |

## Tests

Abbreviations: `U` is `tests/modules/workflow/application/logic/test_plan_check.py`; `S` is
`tests/modules/workflow/application/services/test_plan_check_service.py`; `P` is
`tests/modules/workflow/application/ports/test_files.py`; `D` is `tests/modules/workflow/adapters/test_disk_files.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_marker_is_the_exact_literal_validate_writes:18` | moved | `U::test_the_marker_is_the_exact_literal_validate_writes` |  |
| `test_a_plan_matches_when_the_short_id_is_its_final_segment:22` | moved | `U::test_a_plan_matches_when_the_short_id_is_its_final_segment` |  |
| `test_one_cards_plan_never_answers_for_another:27` | moved | `U::test_one_cards_plan_never_answers_for_another` | adds the bare `deadbeefa32af745.md` |
| `test_only_md_files_match:35` | moved | `U::test_only_md_files_match` |  |
| `test_a_missing_or_non_string_filename_matches_nothing:43` | moved | `U::test_a_missing_or_non_string_filename_matches_nothing` |  |
| `test_the_newest_matching_plan_wins:48` | moved | `U::test_the_newest_matching_plan_wins` |  |
| `test_pick_plan_is_none_when_nothing_matches:65` | moved | `U::test_pick_plan_is_none_when_nothing_matches` |  |
| `test_an_already_short_lowercase_id_passes_straight_through:74` | reshaped | `U::test_an_already_short_lowercase_id_passes_straight_through` | through the public `card_short_id`, not `_card_short_id` |
| `test_a_full_uuid_resolves_through_dag_short_id:78` | reshaped | `U::test_a_full_uuid_resolves_through_short_id` | renamed: `dag` is not a module of `unlit`; through `card_short_id` |
| `test_a_card_mapping_or_object_resolves_via_its_id_field:86` | reshaped | `U::test_a_card_mapping_or_object_resolves_via_its_id_field` | through `card_short_id` |
| `test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing:94` | reshaped | `U::test_an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing` | a table through `card_short_id`: one row per bad id, each with an id, the whole message asserted |
| `test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins:110` | reshaped | `U::test_the_plans_dir_defaults_under_the_repo_and_an_explicit_one_wins` | through `plans_directory`, not `_plans_dir` |
| `test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run:116` | reshaped | `U::test_neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run` | through `plans_directory`; the whole message asserted |
| `test_a_missing_plans_directory_is_a_normal_answer_not_a_failure:134` | reshaped | `S::test_a_missing_plans_directory_is_a_normal_answer_not_a_failure` | over `FakeFiles` instead of `tmp_path` |
| `test_a_listable_directory_with_no_matching_plan_finds_nothing:140` | reshaped | `S::test_a_listable_directory_with_no_matching_plan_finds_nothing` | over `FakeFiles` instead of `tmp_path` |
| `test_validated_only_when_the_marker_is_literally_present:146` | reshaped | `S::test_validated_only_when_the_marker_is_literally_present` | over `FakeFiles` instead of `tmp_path` |
| `test_a_plan_that_merely_discusses_the_marker_still_counts:167` | reshaped | `S::test_a_plan_that_merely_discusses_the_marker_still_counts` | over `FakeFiles` instead of `tmp_path` |
| `test_a_near_miss_marker_is_not_validated:183` | reshaped | `S::test_a_near_miss_marker_is_not_validated` | over `FakeFiles` instead of `tmp_path` |
| `test_the_newest_plan_on_disk_decides:197` | reshaped | `S::test_the_newest_plan_on_disk_decides` | over `FakeFiles` instead of `tmp_path`; the whole result asserted |
| `test_the_card_may_arrive_as_a_uuid_or_a_mapping:210` | reshaped | `S::test_the_card_may_arrive_as_a_uuid_or_a_mapping` | over `FakeFiles` instead of `tmp_path` |
| `test_the_repo_dir_default_finds_the_plans_under_dot_claude:221` | reshaped | `S::test_the_repo_dir_default_finds_the_plans_under_dot_claude` | over `FakeFiles` instead of `tmp_path`; the whole result asserted |
| `test_an_unreadable_plan_is_found_but_not_validated_and_says_why:228` | reshaped | `S::test_an_unreadable_plan_is_found_but_not_validated_and_says_why` | `FakeFiles.refused` holds the `PermissionError` `am` injected through `read=`; the whole result, `error` included, asserted |
| `test_a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash:245` | reshaped | `S::test_a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash` | over `FakeFiles` instead of `tmp_path`; the exact `error` text asserted |
| `test_a_directory_named_like_a_plan_is_unreadable_not_a_crash:258` | reshaped | `S::test_a_directory_named_like_a_plan_is_unreadable_not_a_crash` | over `FakeFiles` instead of `tmp_path`; the exact `[Errno 21]` text asserted |
| `test_a_plans_dir_that_is_a_file_reports_no_plan:268` | reshaped | `S::test_a_plans_dir_that_is_a_file_reports_no_plan` | over `FakeFiles` instead of `tmp_path` |
| `test_a_successful_read_carries_no_error_key:276` | reshaped | `S::test_a_successful_read_carries_no_error_key` | over `FakeFiles` instead of `tmp_path` |
| `test_the_gate_wants_both_found_and_validated:281` | reshaped | `S::test_the_gate_wants_both_found_and_validated` | over `FakeFiles` instead of `tmp_path` |
| `test_the_gate_is_closed_for_an_unreadable_plan:298` | reshaped | `S::test_the_gate_is_closed_for_an_unreadable_plan` | `FakeFiles.refused` holds the `PermissionError` `am` injected through `read=` |
| `test_the_gate_is_closed_for_anything_that_is_not_a_result_dict:308` | moved | `U::test_the_gate_is_closed_for_anything_that_is_not_a_result_dict` | adds an object that is no mapping |
| `test_marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line:329` | reshaped | `S::test_marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line` | over `FakeFiles` instead of `tmp_path`; the whole bytes asserted |
| `test_marking_a_plan_twice_leaves_the_bytes_identical:342` | reshaped | `S::test_marking_a_plan_twice_leaves_the_bytes_identical` | over `FakeFiles` instead of `tmp_path` |
| `test_a_plan_with_no_trailing_newline_gains_one_before_the_marker:356` | reshaped | `S::test_a_plan_with_no_trailing_newline_gains_one_before_the_marker` | over `FakeFiles` instead of `tmp_path` |
| `test_a_marked_plan_reads_back_as_validated_through_find_validated_plan:368` | reshaped | `S::test_a_marked_plan_reads_back_as_validated_through_find_validated_plan` | over `FakeFiles` instead of `tmp_path` |
| `test_a_relative_plan_path_is_rooted_at_the_worktree:384` | reshaped | `S::test_a_relative_plan_path_is_rooted_at_the_worktree` | over `FakeFiles` instead of `tmp_path`; the decoy's bytes asserted unchanged |
| `test_a_relative_plan_path_without_a_worktree_is_a_caller_bug:405` | reshaped | `S::test_a_relative_plan_path_without_a_worktree_is_a_caller_bug` | over `FakeFiles` instead of `tmp_path`; one row per worktree, each with an id; the whole message asserted and nothing read |
| `test_a_missing_plan_file_is_not_swallowed:418` | reshaped | `S::test_a_missing_plan_file_is_not_swallowed` | over `FakeFiles` instead of `tmp_path`; the whole message asserted |
| `test_a_plan_whose_prose_mentions_the_marker_is_left_untouched:425` | reshaped | `S::test_a_plan_whose_prose_mentions_the_marker_is_left_untouched` | over `FakeFiles` instead of `tmp_path` |
| `test_an_empty_plan_becomes_exactly_the_marker_line:441` | reshaped | `S::test_an_empty_plan_becomes_exactly_the_marker_line` | over `FakeFiles` instead of `tmp_path` |
| `test_a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched:452` | reshaped | `S::test_a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched` | over `FakeFiles` instead of `tmp_path`; the whole message asserted |
| `test_an_absolute_plan_path_ignores_the_worktree:466` | reshaped | `S::test_an_absolute_plan_path_ignores_the_worktree` | over `FakeFiles` instead of `tmp_path` |
| `test_an_empty_plan_path_is_a_caller_bug:482` | reshaped | `S::test_an_empty_plan_path_is_a_caller_bug` | over `FakeFiles` instead of `tmp_path`; one row per plan path, each with an id; nothing listed, read or written |

## Added

- `U::test_the_plan_path_is_absolute_as_given_or_rooted_at_the_worktree`: `resolved_plan_path` as a table; an absolute
  path ignores the worktree, a relative one is rooted at it, and both are stripped first.
- `U::test_the_suffix_is_empty_for_a_marked_text_and_ends_every_other_with_the_marker_line`: `marker_suffix` for an
  empty plan, a plan with and without a trailing newline, and a plan whose prose quotes the marker.
- `S::test_a_bad_card_id_or_no_folder_raises_before_any_folder_is_listed`: nothing is listed or read before the
  `ValueError`.
- `S::test_a_plan_gone_between_the_listing_and_the_read_is_unreadable_not_a_crash`: a plan listed and gone before the
  read is found, not validated, and its `error` says `[Errno 2]`.
- `S::test_a_plans_dir_with_a_trailing_slash_gives_a_path_with_one_slash`: the `path` is `os.path.join`'s.
- `S::test_a_plans_folder_that_refuses_listing_reports_no_plan`: a `PermissionError` listing reads as no plan.
- `S::test_marking_a_folder_raises_and_writes_nothing`: `IsADirectoryError` reaches the caller.
- `S::test_a_plan_with_windows_line_endings_keeps_them_and_gains_the_marker_line`: the plan's `\r\n` bytes are kept
  and the marker line ends with `\n`.
- `P::test_the_fake_answers`, `P::test_the_fake_refuses`, `P::test_the_fake_appends`: the fake's answers and error
  texts, pinned equal to the real file system's.
- `D::test_the_names_in_a_folder_are_listed`, `D::test_listing_a_missing_folder_or_a_file_raises`,
  `D::test_a_file_is_read_as_utf8`, `D::test_a_windows_or_old_mac_line_ending_is_read_as_a_newline`,
  `D::test_reading_raises_what_the_file_system_says`, `D::test_appending_keeps_every_byte_already_there`,
  `D::test_appending_to_a_missing_file_creates_it`: `DiskFiles` on real files.
```

- [ ] **Step 7: Run the map guards**

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: PASS. A failure names the map line whose test does not exist, or the Findings entry whose last sentence is not a closing.

- [ ] **Step 8: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/application/services tests/modules/workflow/application/services docs/project/engine-test-map/test_plan_check.md
git commit -m "feat(workflow): PlanCheckService finds and signs off a card's plan"
```

### Task 5: Replay the 41 recorded `plan_check` cases

**Files:**
- Create: `tests/modules/workflow/steps_recording.py` (support; the later step cards reuse it)
- Test: `tests/modules/workflow/application/services/test_plan_check_replay.py` (integration)
- Create: `docs/project/engine-test-map/steps_seam_plan_check.md`

**Interfaces:**
- Consumes: `PlanCheckService` (Task 4); `matches_card`, `pick_plan`, `has_validated_plan` (Task 2); `FakeFiles` with `write`, `mkdir`, `files`, `refused`, `list_names` (Task 3).
- Produces, in `tests.modules.workflow.steps_recording`: `RECORDING: Path`; `Case` (frozen dataclass: `id: str`, `call: str`, `given: dict[str, Any]`, `returned: Any`, `raised: dict[str, Any] | None`, `observed: dict[str, Any]`); `CASES: tuple[Case, ...]`; `cases(*calls: str) -> list[pytest.ParameterSet]` (id = the case id without its `<call>.` prefix); `expand(value: Any, folder: Path) -> Any`.

How the recording reads (checked against `tests/scenario/recordings/seams/steps.json`): each case's `given.do` is a list of steps. A step is `{"write": {"path", "text"}}`, `{"write_bytes": {"path", "hex"}}` (hex may hold spaces; `bytes.fromhex` takes them), `{"mkdir": path}`, `{"capture": {"git": [<case>, "hash-object", path], "name"}}` or `{"call": name, "args": {...}, "runner"?: {...}}`. `returned` holds one `{"returned": v}` or `{"raised": {"type", "message", "attributes"}}` per call, in order; `{"$returned": n}` in an argument is the value the `n`-th call returned. An argument may nest a marker inside a mapping (`{"id": {"$join": [...]}}`). `observed` may hold `files` (path → text), `dirs` (path → sorted names) and `captured` (name → `<sha:N>`).

- [ ] **Step 1: Write the recording reader**

Run `uv run xarch where tests/modules/workflow/steps_recording.py` (support), then create `tests/modules/workflow/steps_recording.py`:

```python
"""The steps' seam recording (`tests/scenario/recordings/seams/steps.json`) as its replays read it: every case, and the
`<case>` placeholder undone.

The recording is read from `tests/scenario/` and never written.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

RECORDING = Path(__file__).parents[2] / "scenario" / "recordings" / "seams" / "steps.json"
"""The steps' seam recording, as `am` made it."""


@dataclass(frozen=True)
class Case:
    """One case of the recording, as stored: `given.do` is its steps in order, `returned` one answer per call."""

    id: str
    call: str
    given: dict[str, Any]
    returned: Any
    raised: dict[str, Any] | None
    observed: dict[str, Any]


CASES: tuple[Case, ...] = tuple(Case(**entry) for entry in json.loads(RECORDING.read_text(encoding="utf-8"))["cases"])
"""Every case of the recording, in its order."""


def cases(*calls: str) -> list[pytest.ParameterSet]:
    """A `pytest.param` of each case whose `call` is one of `calls`, in recording order; its id is the case's id without
    the `<call>.` prefix."""
    return [pytest.param(case, id=case.id.removeprefix(f"{case.call}.")) for case in CASES if case.call in calls]


def expand(value: Any, folder: Path) -> Any:
    """`value` with every `<case>` in its strings replaced by `folder`, through lists, dict keys and dict values; any
    other value is kept."""
    if isinstance(value, str):
        return value.replace("<case>", str(folder))
    if isinstance(value, list):
        return [expand(each, folder) for each in value]
    if isinstance(value, dict):
        return {expand(key, folder): expand(each, folder) for key, each in value.items()}
    return value
```

- [ ] **Step 2: Write the replay**

Run `uv run xarch where tests/modules/workflow/application/services/test_plan_check_replay.py` (integration tier), then create `tests/modules/workflow/application/services/test_plan_check_replay.py`:

```python
"""The `plan_check` cases of the steps' seam recording, replayed against the step's pure rules and `PlanCheckService`
over `FakeFiles`: one fake and one service per case, its steps in order."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.modules.workflow.steps_recording import CASES, Case, cases, expand
from unlit.modules.workflow.application.logic.plan_check import has_validated_plan, matches_card, pick_plan
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService

STEPS = frozenset({"write", "write_bytes", "mkdir", "capture", "call"})
CALLS = frozenset({"matches_card", "pick_plan", "has_validated_plan", "find_validated_plan", "mark_validated"})
OBSERVED = frozenset({"files", "dirs", "captured"})
REFUSALS: dict[str, Callable[[int, str], OSError]] = {"PermissionError": PermissionError}


def kind(step: dict[str, Any]) -> str:
    return "call" if "call" in step else next(iter(step))


def test_every_recorded_plan_check_case_is_replayed():
    recorded = [case for case in CASES if case.call == "plan_check"]
    steps = [step for case in recorded for step in case.given["do"]]

    assert (len(recorded), len({case.id for case in recorded})) == (41, 41)
    assert {kind(step) for step in steps} == STEPS
    assert {step["call"] for step in steps if "call" in step} == CALLS
    assert {key for case in recorded for key in case.observed} <= OBSERVED


def argument(value: Any, answers: list[dict[str, Any]], folder: Path) -> Any:
    if isinstance(value, dict) and set(value) == {"$path"}:
        return Path(expand(value["$path"], folder))
    if isinstance(value, dict) and set(value) == {"$join"}:
        return "".join(value["$join"])
    if isinstance(value, dict) and set(value) == {"$returned"}:
        return answers[value["$returned"]]["returned"]
    if isinstance(value, dict):
        return {key: argument(each, answers, folder) for key, each in value.items()}
    if isinstance(value, list):
        return [argument(each, answers, folder) for each in value]
    return expand(value, folder)


def refusals(runner: dict[str, Any] | None, files: FakeFiles) -> dict[Path, OSError]:
    if runner is None:
        return {}
    assert runner["inner"] == "read_file"
    return {
        path: REFUSALS[answer["raise"]["type"]](answer["raise"]["errno"], answer["raise"]["message"])
        for answer in runner["answers"]
        for path in files.files
        if str(path).endswith(answer["when_suffix"])
    }


def outcome(act: Callable[[], Any]) -> dict[str, Any]:
    try:
        return {"returned": act()}
    except (ValueError, OSError) as error:
        return {"raised": {"type": type(error).__name__, "message": str(error)}}


def called(step: dict[str, Any], files: FakeFiles, service: PlanCheckService, answers: list[dict[str, Any]],
           folder: Path) -> dict[str, Any]:
    targets: dict[str, Callable[..., Any]] = {
        "matches_card": matches_card,
        "pick_plan": pick_plan,
        "has_validated_plan": has_validated_plan,
        "find_validated_plan": service.find_validated_plan,
        "mark_validated": service.mark_validated,
    }
    arguments = {name: argument(value, answers, folder) for name, value in step["args"].items()}
    before = dict(files.refused)
    files.refused.update(refusals(step.get("runner"), files))
    answer = outcome(lambda: targets[step["call"]](**arguments))
    files.refused = before
    return answer


def arrange(step: dict[str, Any], files: FakeFiles, captured: dict[str, bytes], folder: Path) -> None:
    if "write" in step:
        files.write(Path(expand(step["write"]["path"], folder)), step["write"]["text"])
    elif "write_bytes" in step:
        files.write(Path(expand(step["write_bytes"]["path"], folder)), bytes.fromhex(step["write_bytes"]["hex"]))
    elif "mkdir" in step:
        files.mkdir(Path(expand(step["mkdir"], folder)))
    else:
        captured[step["capture"]["name"]] = files.files[Path(expand(step["capture"]["git"][-1], folder))]


def recorded(answer: dict[str, Any]) -> dict[str, Any]:
    if "raised" in answer:
        return {"raised": {"type": answer["raised"]["type"], "message": answer["raised"]["message"]}}
    return answer


@pytest.mark.parametrize("case", cases("plan_check"))
def test_a_plan_check_case_answers_what_am_recorded(case: Case):
    folder = Path("/replay") / case.id
    files = FakeFiles(folders=[folder])
    service = PlanCheckService(files)
    answers: list[dict[str, Any]] = []
    captured: dict[str, bytes] = {}

    for step in case.given["do"]:
        if "call" in step:
            answers.append(called(step, files, service, answers, folder))
        else:
            arrange(step, files, captured, folder)

    observed = expand(case.observed, folder)
    tokens = observed.get("captured", {})
    assert answers == [recorded(answer) for answer in expand(case.returned, folder)]
    assert {path: files.files[Path(path)].decode("utf-8") for path in observed.get("files", {})} == observed.get("files", {})
    assert {path: sorted(files.list_names(Path(path))) for path in observed.get("dirs", {})} == observed.get("dirs", {})
    assert set(captured) == set(tokens)
    assert {(a, b): captured[a] == captured[b] for a in captured for b in captured} == {
        (a, b): tokens[a] == tokens[b] for a in tokens for b in tokens
    }
```

- [ ] **Step 3: Run it**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_plan_check_replay.py`
Expected: PASS, `42 passed` (the census test and the 41 cases). Everything the replay needs exists after Task 4, so it passes on its first run. To see that it can fail, change the last line of `marker_suffix` in `unlit/modules/workflow/application/logic/plan_check.py` to `return f"{separator}{VALIDATED_MARKER}"` (no final newline), run the replay again and watch the `mark_validated` cases fail on the recorded file texts, then revert that line and run it once more to see `42 passed`.

- [ ] **Step 4: Write the seam map**

Create `docs/project/engine-test-map/steps_seam_plan_check.md` (one row per case, in recording order):

```markdown
# Seam map: the `plan_check` step's recorded cases

Source: card `b0619ec5`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1); its 41 cases whose `call` is `plan_check`. The `am` tests behind them are mapped in
[test_plan_check.md](test_plan_check.md).

Each replay undoes the recording's masks per case, with the case folder `/replay/<id>` held by a fresh `FakeFiles`:
`<case>` is the case folder. A masked `<sha:N>` (a `git hash-object` of a plan file) is not compared as a value: two
captures hold equal bytes exactly when their recorded tokens are equal. A raised call is asserted by its class name and
its whole message.

## Findings

1. **Not on disk.** The cases are replayed over `FakeFiles`, whose error texts are pinned equal to the real file
   system's, not on real files ([test_plan_check.md, Finding 1](test_plan_check.md#findings)). Milestone 5 (the
   whole-run replay runs the step on disk).

## Tests

Abbreviations: `R` is `tests/modules/workflow/application/services/test_plan_check_replay.py`.

`R::test_every_recorded_plan_check_case_is_replayed` fails the gate when the recording's `plan_check` cases change: 41
unique ids, every step one of `write`, `write_bytes`, `mkdir`, `capture` and `call`, and every call one of
`matches_card`, `pick_plan`, `has_validated_plan`, `find_validated_plan` and `mark_validated`.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `a_plan_matches_when_the_short_id_is_its_final_segment` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_matches_when_the_short_id_is_its_final_segment]` |  |
| `one_cards_plan_never_answers_for_another` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[one_cards_plan_never_answers_for_another]` |  |
| `only_md_files_match` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[only_md_files_match]` |  |
| `a_missing_or_non_string_filename_matches_nothing` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_missing_or_non_string_filename_matches_nothing]` |  |
| `the_newest_matching_plan_wins` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_newest_matching_plan_wins]` |  |
| `pick_plan_is_none_when_nothing_matches` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[pick_plan_is_none_when_nothing_matches]` |  |
| `a_full_uuid_resolves_through_dag_short_id` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_full_uuid_resolves_through_dag_short_id]` |  |
| `an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_uppercase_or_malformed_card_id_raises_rather_than_matching_nothing]` |  |
| `neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[neither_plans_dir_nor_repo_dir_is_a_caller_bug_not_a_first_run]` |  |
| `a_missing_plans_directory_is_a_normal_answer_not_a_failure` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_missing_plans_directory_is_a_normal_answer_not_a_failure]` |  |
| `a_listable_directory_with_no_matching_plan_finds_nothing` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_listable_directory_with_no_matching_plan_finds_nothing]` |  |
| `validated_only_when_the_marker_is_literally_present` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[validated_only_when_the_marker_is_literally_present]` |  |
| `a_plan_that_merely_discusses_the_marker_still_counts` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_that_merely_discusses_the_marker_still_counts]` |  |
| `a_near_miss_marker_is_not_validated` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_near_miss_marker_is_not_validated]` |  |
| `the_newest_plan_on_disk_decides` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_newest_plan_on_disk_decides]` |  |
| `the_card_may_arrive_as_a_uuid_or_a_mapping` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_card_may_arrive_as_a_uuid_or_a_mapping]` |  |
| `the_repo_dir_default_finds_the_plans_under_dot_claude` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_repo_dir_default_finds_the_plans_under_dot_claude]` |  |
| `an_unreadable_plan_is_found_but_not_validated_and_says_why` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_unreadable_plan_is_found_but_not_validated_and_says_why]` | the recorded `read_file` refusal is a `PermissionError` in `FakeFiles.refused` for that call |
| `a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_that_is_not_valid_utf8_is_unreadable_not_a_crash]` |  |
| `a_directory_named_like_a_plan_is_unreadable_not_a_crash` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_directory_named_like_a_plan_is_unreadable_not_a_crash]` |  |
| `a_plans_dir_that_is_a_file_reports_no_plan` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plans_dir_that_is_a_file_reports_no_plan]` |  |
| `a_successful_read_carries_no_error_key` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_successful_read_carries_no_error_key]` |  |
| `the_gate_wants_both_found_and_validated` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_gate_wants_both_found_and_validated]` |  |
| `the_gate_is_closed_for_an_unreadable_plan` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_gate_is_closed_for_an_unreadable_plan]` | the recorded `read_file` refusal is a `PermissionError` in `FakeFiles.refused` for that call |
| `the_gate_is_closed_for_anything_that_is_not_a_result_dict` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[the_gate_is_closed_for_anything_that_is_not_a_result_dict]` |  |
| `marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[marking_an_unmarked_plan_appends_the_marker_as_its_own_last_line]` |  |
| `marking_a_plan_twice_leaves_the_bytes_identical` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[marking_a_plan_twice_leaves_the_bytes_identical]` | `<sha:N>` compared by equality: the fake's bytes at `before` and `after` are equal |
| `a_plan_with_no_trailing_newline_gains_one_before_the_marker` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_with_no_trailing_newline_gains_one_before_the_marker]` |  |
| `a_marked_plan_reads_back_as_validated_through_find_validated_plan` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_marked_plan_reads_back_as_validated_through_find_validated_plan]` |  |
| `a_relative_plan_path_is_rooted_at_the_worktree` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_relative_plan_path_is_rooted_at_the_worktree]` |  |
| `a_relative_plan_path_without_a_worktree_is_a_caller_bug_none` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_relative_plan_path_without_a_worktree_is_a_caller_bug_none]` |  |
| `a_relative_plan_path_without_a_worktree_is_a_caller_bug_empty` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_relative_plan_path_without_a_worktree_is_a_caller_bug_empty]` |  |
| `a_relative_plan_path_without_a_worktree_is_a_caller_bug_blank` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_relative_plan_path_without_a_worktree_is_a_caller_bug_blank]` |  |
| `a_missing_plan_file_is_not_swallowed` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_missing_plan_file_is_not_swallowed]` |  |
| `a_plan_whose_prose_mentions_the_marker_is_left_untouched` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_whose_prose_mentions_the_marker_is_left_untouched]` |  |
| `an_empty_plan_becomes_exactly_the_marker_line` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_empty_plan_becomes_exactly_the_marker_line]` |  |
| `a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[a_plan_that_is_not_utf8_fails_loudly_and_is_left_untouched]` | `<sha:N>` compared by equality: the fake's bytes at `before` and `after` are equal |
| `an_absolute_plan_path_ignores_the_worktree` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_absolute_plan_path_ignores_the_worktree]` |  |
| `an_empty_plan_path_is_a_caller_bug_none` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_empty_plan_path_is_a_caller_bug_none]` |  |
| `an_empty_plan_path_is_a_caller_bug_empty` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_empty_plan_path_is_a_caller_bug_empty]` |  |
| `an_empty_plan_path_is_a_caller_bug_blank` | replayed | `R::test_a_plan_check_case_answers_what_am_recorded[an_empty_plan_path_is_a_caller_bug_blank]` |  |
```

- [ ] **Step 5: Run the map guards**

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: PASS.

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/workflow/steps_recording.py tests/modules/workflow/application/services/test_plan_check_replay.py docs/project/engine-test-map/steps_seam_plan_check.md
git commit -m "test(workflow): replay the 41 recorded plan_check cases"
```

## Spec coverage

| Spec section | Task |
|---|---|
| §3 placement, every file | Tasks 1-5 (each `xarch where` is a step) |
| §4 moving `short_id`, `test_dag.md` rows, the grep | Task 1 |
| §5.1 pure rules | Task 2 |
| §5.2 port | Task 3, Step 3 |
| §5.3 adapter and the two `LocalFiles` methods | Task 3, Steps 8-9 |
| §5.4 service | Task 4 |
| §5.5 fake | Task 3, Step 4 |
| §6.1 unit tests | Task 2 |
| §6.2 service tests | Task 4 |
| §6.3 the fake's test | Task 3, Step 1 |
| §6.4 the adapter's tests | Task 3, Step 6 |
| §6.5 `test_short_id.py` moved | Task 1 |
| §6.6 replay | Task 5 |
| §7 the two maps | Task 4, Step 6; Task 5, Step 4 |
| §9 review focus 1-5 | Task 4 (1, 2, 3, 5), Task 2 (4) |
| §10 done when | the gates at the end of Task 5 |
