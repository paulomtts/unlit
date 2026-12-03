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
