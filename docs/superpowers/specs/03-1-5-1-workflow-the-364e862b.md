# 03.1.5.1 workflow: the role files and their loader — spec

Card `364e862b`, milestone 1 (inner rings) of phase 03, first subtask of story S5 (`849b7224`). Built on `c6e726c`.
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`, cited as `am:<path>:<line>`,
with source paths under `src/agent_manager/` and test paths under `tests/`. Never edit, import or install it.

## Intent

`am:roles/loader.py` (298 lines) reads a role's bundle (`system.md`, `policy.toml`, `VENDORED.lock`, and the vendored
`methodology/*.md` files) from a folder shipped inside the package, validates it, and hands back one frozen
`RoleBundle`, or raises one `RoleBundleError` naming the role, the offending path and a reason. Its 37 test functions
(`am:tests/roles/test_loader.py`) come over with it, and so do the bundle files themselves, as data.

What a caller sees does not change: the same records with the same fields and validation, the same reasons in the
same order of checks, the same error message shape, the same eight shipped roles with byte-identical text. Four
things change, none of them behaviour:

1. **The split.** `am`'s loader mixes reading with checking. In `unlit` the records, the error and every check that
   needs no file system go to `domain/`; the reading (folder listing, file reads, TOML parsing, the symlink check)
   goes to an adapter behind a new read port (card; *design* §6 lines 138-140).
2. **The names of the entry points.** `am`'s top-level functions `bundles_dir()`, `list_roles(root)` and
   `load_role(name, *, root)` become a class, because a file of `adapters/` holds classes, never a public top-level
   function (`docs/project/testing.md` §9, guard `holds`): `PackagedRoleFiles(files, root=None)` with
   `BUNDLES`, `names()` and `load(name)`.
3. **The home of the data.** `am:roles/bundles/` becomes `unlit/modules/workflow/adapters/bundles/`.
4. **No `#` comments, contract-only docstrings** (*design* §3 line 60), and tests reshaped to
   `docs/project/testing.md` (*design* §7 lines 176-181).

## Inherited constraints

| Constraint | From |
|---|---|
| The role files are carried as data; only tool names change (`brd`, `am` → `unlit`); no other word changes. | *design* §5 lines 118-119 |
| Where a person, an agent or a repository sees `am`, `brd`, `AM_...`, `am-key:`, write `unlit`, `UNLIT_...`, `unlit-key:`. | *design* §5 lines 112-116; card |
| `roles/*` goes to the `workflow` module. | *design* §6 line 146 |
| Pure code to `domain/` or `application/logic/`; code that touches the outside to `adapters/` behind a port. | *design* §6 lines 138-140 |
| `pydantic` only where records are validated on the way in or out, and only where the profile allows it. | *design* §3 lines 57-59, §6 lines 152-154 |
| No `#` comments, contract-only docstrings, every guard on. | *design* §3 line 60 |
| Code moves, never changes what it does. | *design* §6 lines 161-162; card |
| Tests reshaped to the tier their folder gives; no test reaches a private name; nothing skipped. | *design* §7 lines 177-181 |
| A test map lists every `am` test against its `unlit` proof or `left` with the reason; an unproved behaviour is a finding. | *design* §7 lines 186-191 |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. | *design* §3 lines 54-56; card |
| No command; nothing wired into `unlit/cli/` or `unlit/bootstrap/`; `pygents` and `grafo` not used. | card |
| Nothing under `tests/scenario/` is edited. | card; *design* §7 line 192 |

## Placement (verified with `uv run xarch where` and a scratch `xarch check --strict`, reverted)

| Path | Part | May use | Its test |
|---|---|---|---|
| `unlit/modules/workflow/domain/errors.py` (add `RoleBundleError`) | `domain/` | `pydantic`; no I/O, no `Path.resolve` | unit: `tests/modules/workflow/domain/test_errors.py` (exists; add tests) |
| `unlit/modules/workflow/domain/roles.py` (new) | `domain/` | same | unit: `tests/modules/workflow/domain/test_roles.py` |
| `unlit/modules/workflow/application/ports/role_files.py` (new) | `application/ports/` | no library | integration: `tests/modules/workflow/application/ports/test_role_files.py` |
| `tests/fakes/fake_role_files.py` (new) | fakes | — | named by the port test |
| `unlit/modules/workflow/adapters/packaged_role_files.py` (new) | `adapters/` | `infra/`, ports, domain; not `pydantic`; no `.resolve()` | unit: `tests/modules/workflow/adapters/test_packaged_role_files.py` |
| `unlit/modules/workflow/adapters/bundles/<role>/...` (27 data files) | `adapters/` | — | through the adapter test |

What the scratch run proved, so the planner need not rediscover it:

- An adapter file must import from `infra/` (`parts.adapters.imports.must`): the adapter takes
  `unlit.infra.files.LocalFiles`. `LocalFiles` already has every read the adapter needs: `read_text` (`None` when
  missing), `read_bytes`, `is_folder`, `real_path` (symlinks followed, the stand-in for the banned `.resolve()`).
  `unlit/infra/files.py` is not changed. Listing a folder (`iterdir`, `glob`, `is_dir`) is done with `pathlib` in the
  adapter, which its `uses.never` allows.
- A port nothing names fails `dead-code`; the adapter names it by subclassing it: `class PackagedRoleFiles(RoleFiles)`.
- A read port with no fake fails `stand-ins`; a fake no test names fails `dead-code`. So `FakeRoleFiles` exists and the
  port's own integration-tier test names it (B6). With these three, `xarch check --strict` is clean.
- The data folder under `adapters/` is not flagged, and `uv build --wheel` ships all 27 files with the default
  `uv_build` settings (`pyproject.toml` `[tool.uv.build-backend] module-root = ""`); `pyproject.toml` is not changed.
- `pydantic` may not be imported by `adapters/` nor by its tests, so every `ValidationError` is caught in `domain/`
  and the immutability test lives in the domain test.

No `workflow/infra/` folder is created (no part covers it). `application/controller.py` is not changed.

## Behaviour

### B1. The data files

The 27 files of `am:roles/bundles/` (not 29, as *design* line 118 says: `find -type f` counts 27) are copied
byte-identical to `unlit/modules/workflow/adapters/bundles/`, same relative paths:

- `<role>/system.md`, `<role>/policy.toml`, `<role>/VENDORED.lock` for each of `coder`, `explorer`, `plan_critic`,
  `planner`, `resolver`, `reviewer`, `spec_author`, `spec_critic` (24 files);
- `coder/methodology/test-driven-development.md`, `planner/methodology/writing-plans.md`,
  `spec_author/methodology/writing-plans.md` (3 files).

No line changes: none of the 27 files contains `am`, `brd`, `AM_`, `am-key`, `agent-manager` or `agent_manager` as a
word (checked with `grep -rlE '\bam\b|\bbrd\b|AM_|am-key|agent.manager'`, no hit). The three methodology files are
hash-locked in their `VENDORED.lock`; any edit would make `load` raise the drift error. No `__init__.py` is added
under `bundles/`. After the copy, `diff -r /home/mtts/Code/agent-manager-pin/src/agent_manager/roles/bundles
unlit/modules/workflow/adapters/bundles` prints nothing.

### B2. `RoleBundleError` (`am:roles/loader.py:34-47`), in `domain/errors.py`

`RoleBundleError(RuntimeError)`, `__init__(self, reason: str, *, role: str, path: Path)`, sets `reason`, `role`,
`path`; `str(error) == f"role {role!r}: {reason} ({path})"`. It is an `Exception`, so it fits
`Workflow.validate(role_errors=...)` (`unlit/modules/workflow/domain/phases.py:85-90`) unchanged.

### B3. The records (`am:roles/loader.py:28-114`), in `domain/roles.py`

Carried as they are, `pydantic` models frozen with `extra="forbid"` (a private shared base is fine):

- `HARNESS_KEY = re.compile(r"^[a-z][a-z0-9_-]*$")`, module constant.
- `Policy`: `allowed_tools: list[str]` (at least one; every entry non-blank), `default_model: dict[str, str]` (at least
  one; every key matches `HARNESS_KEY`, else `"{key!r} is not a harness name"`; every value non-blank, else
  `"default model for {key!r} is empty"`), `max_attempts: int` (`> 0`, strict: `"two"` and `true` refused),
  `required_capabilities: list[str]` (default `[]`; every entry non-blank). Non-blank failure text:
  `"entries must be non-empty strings"`.
- `VendoredFile`: `file: str` (non-empty), `upstream: str` (non-empty), `sha256: str` (`^[0-9a-f]{64}$`).
- `VendorLock`: `vendored: list[VendoredFile]` (default `[]`).
- `RoleBundle`: `name: str` (non-empty), `system: str` (non-empty), `policy: Policy`, `methodology: dict[str, str]`
  (default `{}`).

Assigning to a field of any of them raises `pydantic.ValidationError`; two equal loads compare equal.

### B4. The checks that need no file system, in `domain/roles.py`

Each raises `RoleBundleError` with exactly this reason and path. They are methods on the records (a `domain/` file
holds classes); the names below are the interface the planner fixes, the texts are fixed by `am`:

| Check | Reason | `path` | From |
|---|---|---|---|
| `RoleBundle.check_name(name, *, root)`: `name` in `{"", ".", ".."}` or `name != Path(name).name` | `not a role name` | `root` | `:139-140` |
| `RoleBundle.check_system(text, *, role, path) -> str`: `text.strip()` is empty | `system.md is empty` | `path` | `:170-174` |
| `Policy.parse(data, *, role, path) -> Policy`: schema fails | `policy.toml did not validate: {ValidationError}` | `path` | `:187-194` |
| `VendorLock.parse(data, *, role, path) -> VendorLock`: schema fails | `VENDORED.lock did not validate: {ValidationError}` | `path` (the lock) | `:199-204` |
| `VendoredFile.check_filename(*, role, lock_path)`: `file` in `{"", ".", ".."}` or `file != Path(file).name` | `lock entry {file!r} is not a plain filename inside methodology/` | lock path | `:251-256` |
| `VendoredFile.check_digest(content: bytes, *, role, path)`: `sha256(content).hexdigest() != sha256` | `vendored {file!r} has drifted from {upstream}: VENDORED.lock records {sha256}, the file hashes to {digest} -- re-sync deliberately or restore the file` | the methodology file | `:218-226` |
| `VendorLock.check_no_orphans(present, *, role, methodology_dir)`: names in `present` not in the lock, sorted | `methodology files with no VENDORED.lock entry: ` + `", ".join(orphans)` | `methodology_dir` | `:274-298` |

The duplicate-entry check (`VENDORED.lock has two entries for {file!r}`, path the lock, `:211-216`) runs per entry,
in lock order, against the entries already loaded, so its place in the order of B5 is kept; the planner may make it a
`VendorLock` method taking the names already seen, or keep it in the adapter loop.

### B5. `RoleFiles` port and `PackagedRoleFiles` adapter (`am:roles/loader.py:117-271`)

Port, `application/ports/role_files.py`:

```python
class RoleFiles(Protocol):
    def names(self) -> list[str]: ...
    def load(self, name: str) -> RoleBundle: ...
```

Adapter, `adapters/packaged_role_files.py`: `class PackagedRoleFiles(RoleFiles)`, with
`BUNDLES: ClassVar[Path] = Path(__file__).parent / "bundles"` and `__init__(self, files: LocalFiles, root: Path |
None = None)`; `root=None` means `BUNDLES`.

`names()` (`am:list_roles`, `:121-136`): `[]` when the root is not a folder; else the sorted names of the root's
sub-folders, leaving out names that start with `.` or `_`; files are not roles.

`load(name)` (`am:load_role`, `:139-162`) runs these checks in this order; the first that fails raises:

1. B4 `check_name` (before joining, so `"../coder"` never loads a bundle planted above the root).
2. `root / name` is not a folder → `no such role bundle`, path the bundle folder (a file there counts as missing).
3. `system.md`: read (see "Reading a file" below), then B4 `check_system`.
4. `policy.toml`: read, parse as TOML (`file is not valid TOML: {TOMLDecodeError}`, path the file), then
   `Policy.parse`.
5. `VENDORED.lock`: read, parse as TOML (same reason shape), then `VendorLock.parse`.
6. For each lock entry in order: duplicate check (B4); `check_filename`; `methodology/<file>` is not a file →
   `VENDORED.lock names {file!r}, which does not exist`, path the methodology file; its real path is not inside the
   real path of `methodology/` (both through `LocalFiles.real_path`) → `methodology file {file!r} resolves outside the
   bundle`, path the methodology file; read its text; `check_digest` over its raw bytes (`LocalFiles.read_bytes`, so
   line endings are hashed as they are on disk while the text keeps Python's newline translation, as in `am`).
7. When `methodology/` is a folder: `check_no_orphans` over the names of its `*.md` files.
8. Return `RoleBundle(name=name, system=..., policy=..., methodology={file: text, ...})` in lock order.

Reading a file (`am:_read_text`, `:150-162`): `LocalFiles.read_text` returning `None` → `file is missing`;
`UnicodeDecodeError` → `file is not valid UTF-8`; any other `OSError` (a folder where the file should be, no
permission) → `file is unreadable: {strerror}`; path is always the file; the original exception is the cause.

The adapter imports no `pydantic`; the domain's `parse` methods take the TOML mapping.

### B6. `FakeRoleFiles`, `tests/fakes/fake_role_files.py`

`FakeRoleFiles(bundles: Mapping[str, RoleBundle | RoleBundleError] | None = None)`. `names()` returns the sorted keys.
`load(name)` returns the held bundle, raises the held error, and for a name it does not hold raises
`RoleBundleError("no such role bundle", role=name, path=Path(name))`. It exists because a read port must have one
(`stand-ins`); later cards drive services with it.

### Error paths, in one place

Every failure of `load` is a `RoleBundleError`; no `OSError`, `UnicodeDecodeError`, `TOMLDecodeError` or
`ValidationError` escapes, and no partial bundle is returned. `names()` never raises for a missing root.

## Tests

All new test files get an `__init__.py` in each new test folder, as the existing ones do. Table tests use
`pytest.param(..., id=...)` with ids that state the outcome; standalone tests are named for their outcome
(`docs/project/testing.md` §8.2). No test imports a private name. A synthetic bundle is built in `tmp_path` by a
module-level helper of the adapter test (`a_bundle(root, name="coder", *, system=..., policy=..., lock=...,
methodology=None)`, `None` omits that file; and `a_lock_entry(file, text, *, upstream=..., sha256=None)`), as `am`'s
`make_bundle` and `lock_entry` do (`am:tests/roles/test_loader.py:34-74`).

### T1. Domain, unit tier: `tests/modules/workflow/domain/test_roles.py`

Unit because `domain/` is unit-tested and the records are pure: they are built from mappings, no file is touched.

- `test_policy_parse` table: the nine `am` schema-violation rows (`am:test_loader.py:291-319`: missing
  `max_attempts`, `max_attempts = "two"`, `max_attempts = 0`, unknown key, empty `allowed_tools`, blank entry, empty
  `default_model`, `"Claude Code!"` key, empty model) each raise with reason starting `policy.toml did not validate`
  and the given path; plus rows `a boolean max_attempts is refused`, `a blank required capability is refused`.
- `test_a_policy_without_required_capabilities_has_none` (`am:110`).
- `test_a_policy_keeps_every_field` (field values as `am:88`).
- `test_vendor_lock_parse` table: the six `am` lock rows (`am:341-360`) raise with reason starting
  `VENDORED.lock did not validate`; a row `an empty list is a valid lock` returns `VendorLock(vendored=[])`.
- `test_check_name` table: `..`, `.`, `../coder`, `nested/coder`, `""` raise `not a role name` with `role` the name
  and `path` the root; `coder` passes.
- `test_check_system` table: `""` and `"   \n\t\n"` raise `system.md is empty`; any non-blank text is returned as is.
- `test_check_filename` table: `../system.md`, `nested/tdd.md`, `..` raise `not a plain filename`; `tdd.md` passes.
- `test_a_file_whose_bytes_differ_from_the_lock_has_drifted`: reason contains `has drifted`, the file name, both
  digests and the upstream; path the file. `test_a_file_whose_bytes_match_the_lock_passes`.
- `test_methodology_names_with_no_lock_entry_are_orphans`: reason lists the orphans sorted, comma-joined; path the
  folder. `test_no_orphans_passes`.
- `test_a_loaded_bundle_is_immutable` (`am:152`): assigning `system` raises `pydantic.ValidationError`.
- The duplicate check, if the planner puts it on `VendorLock`: a row that a name already seen raises
  `VENDORED.lock has two entries for 'writing-plans.md'`.

### T2. Error, unit tier: `tests/modules/workflow/domain/test_errors.py` (add)

- `test_a_role_bundle_error_names_the_role_the_reason_and_the_path`: attributes kept; `str` is
  `role 'coder': no such role bundle (/x/coder)`.

### T3. Adapter, unit tier: `tests/modules/workflow/adapters/test_packaged_role_files.py`

Unit because `xarch where` gives `adapters/` the unit tier; like `tests/modules/profile/adapters/test_toml_profile_file.py`
it builds real files in `tmp_path` around a real `LocalFiles()`. It imports no `pydantic` and calls no `.resolve()`.

Synthetic bundles (from `am`, same names unless noted):

- `test_loading_a_bundle_returns_its_name_and_verbatim_system_text` (`am:77`).
- `test_loading_a_bundle_exposes_every_policy_field` (`am:88`).
- `test_methodology_documents_are_keyed_by_filename_with_exact_text` (`am:125`).
- `test_two_loads_of_the_same_role_are_equal` (`am:144`).
- `test_names_are_the_sorted_folder_names` (`am:160`), `test_names_leave_out_private_and_dotted_folders_and_files`
  (`am:168`), `test_names_of_a_folder_that_does_not_exist_are_empty` (`am:236`).
- `test_an_unknown_role_raises_naming_the_role` (`am:184`), `test_a_file_where_a_bundle_should_be_is_an_unknown_role`
  (`am:195`).
- `test_a_role_name_that_is_a_path_fragment_is_rejected` table, five rows (`am:204-221`), with a loadable bundle
  planted one level above the root so a join-first loader would succeed.
- `test_an_unreadable_bundle_file_raises` (`am:224`): a folder in place of `system.md` → reason contains
  `unreadable`, path name `system.md`.
- `test_a_missing_bundle_file_raises_naming_it` table, three rows (`am:240-255`).
- `test_an_empty_system_file_raises` table, two rows (`am:258`).
- `test_a_non_utf8_system_file_raises` (`am:269`).
- `test_malformed_policy_toml_raises_with_the_path` (`am:280`): the path is also in `str(error)`.
- `test_a_policy_that_breaks_the_schema_raises_from_its_file` (`am:321`, one row end to end:
  `max_attempts = 0`; the nine rows are T1).
- `test_malformed_lock_toml_raises_with_the_path` (`am:331`).
- `test_a_lock_that_breaks_the_schema_raises_from_its_file` (`am:362`, one row end to end; the six rows are T1).
- `test_a_lock_entry_without_a_file_raises` (`am:372`), `test_a_methodology_file_without_a_lock_entry_raises`
  (`am:382`), `test_a_tampered_vendored_file_raises_the_drift_error` (`am:392`),
  `test_duplicate_lock_entries_raise` (`am:408`).
- `test_a_lock_entry_pointing_outside_the_bundle_is_rejected` table, three rows (`am:425`).
- `test_a_symlinked_methodology_file_is_rejected` (`am:435`).
- New: `test_a_symlink_that_stays_inside_methodology_loads` (a symlink to a sibling file in `methodology/` whose
  bytes match the lock loads; pins that the escape check compares real paths, not "is a symlink").
- New: `test_a_bundle_without_a_methodology_folder_loads_with_no_methodology` (empty lock, no folder: no orphan
  check, `methodology == {}`).

Shipped bundles (`PackagedRoleFiles(LocalFiles())`, no root):

- `test_the_packaged_bundles_sit_beside_the_adapter` (`am:177` reshaped): `BUNDLES.name == "bundles"`,
  `BUNDLES.parent.name == "adapters"`, and a loader built without a root loads `coder`.
- New: `test_the_packaged_bundles_are_the_twenty_seven_files_of_am`: the sorted relative paths of every file under
  `BUNDLES` equal the 27 of B1 (catches a file lost in the copy).
- `test_the_names_are_exactly_the_eight_shipped_roles` (`am:479`).
- `test_every_shipped_bundle_loads` table, eight rows (`am:484`).
- `test_every_shipped_bundle_pins_its_claude_model` table (`am:494`), with `am`'s `DEFAULT_MODELS`.
- `test_shipped_vendored_files_match_their_recorded_hashes` table (`am:499`), reading the lock with `tomllib` and the
  bytes directly, independent of the adapter.
- `test_shipped_lock_and_methodology_folder_agree` table (`am:512`).
- `test_writing_plans_and_tdd_reach_the_roles_that_need_them` (`am:522`).
- `test_a_shipped_bundle_vendors_only_methodology_its_system_prompt_names` table (`am:529`).
- `test_the_resolver_policy_allows_editing_and_retries_once_on_opus` (`am:540`).
- `test_the_resolver_vendors_no_methodology` (`am:549`).
- `test_the_resolver_prompt_states_the_merge_rules` table, ten rows (`am:557-572`), the `am` comment becoming nothing.

### T4. Port, integration tier: `tests/modules/workflow/application/ports/test_role_files.py`

Integration because `xarch where` puts the port's test there, and it is the only tier that may import
`tests/fakes/`. It proves the fake answers as the port promises, through a variable typed `RoleFiles`:
`test_the_fake` table: names come back sorted; a held bundle loads; a held error raises; an unknown name raises
`RoleBundleError` with reason `no such role bundle`.

### Out of the test files

- Packaging: the plan runs `uv build --wheel --out-dir <tmp>` and lists the wheel; 27 files under
  `unlit/modules/workflow/adapters/bundles/` must be in it. Not a pytest: building a wheel is no tier's subject.
- Byte identity with `am`: the plan runs the `diff -r` of B1. Not a pytest: no test may read the `am` checkout.

## The test map (`docs/project/engine-test-map/test_loader.md`)

Same shape as `docs/project/engine-test-map/test_reducers.md`: title `# Test map: \`am\` \`tests/roles/test_loader.py\``,
a source line (commit `74cc2a0`, card `364e862b`), `## Findings` first, `## Where each class went` (records and checks
→ `domain/roles.py`, error → `domain/errors.py`, reading → `adapters/packaged_role_files.py` behind
`application/ports/role_files.py`, data → `adapters/bundles/`), then one row for each of the 37 `am` test functions
with its `unlit` test (path::name, and the row id for a table), as listed in T1-T3. No row is `left`: every `am` test
has a proof. Findings to write:

1. **27 data files, not 29**, and **no line changed**: none contains a tool name; the map lists zero changed lines and
   says so (card: "the map file lists every line changed").
2. **The entry points are renamed**: `bundles_dir()` → `PackagedRoleFiles.BUNDLES`, `list_roles(root)` →
   `PackagedRoleFiles(files, root).names()`, `load_role(name, root=)` → `.load(name)`; required by `holds`.
3. **The port's test proves the fake, not the adapter**: the port has no use case yet; its integration test exists so
   the fake is named (`dead-code`). The adapter's behaviour is proved by T3.
4. **Packaging and byte identity are proved by a command in the plan, not by a test** (see "Out of the test files").
5. **Callers left for other cards**: `am:prompt.py`, `am:dispatch.py`, `am:workflow/phases.py:103` and their tests
   (`am:tests/test_prompt.py`, `am:tests/roles/test_{critic,document,one_shot,reviewer}_briefs.py`,
   `am:tests/harness/test_claude.py:59`) use the loader but are not this card's; they are not rows of this map.

## Hand-off to the planner

- Copy the data first (`cp -r`), run the `diff -r` and the 27-file count, then write the domain (T1, T2), the port and
  fake (T4), the adapter (T3), then the test map. Run `uv run xarch where <path>` before creating each file.
- Each task ends with `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` green. If
  `xarch check` flags anything this spec says it accepts, stop and report it; never loosen the profile or a guard.
- Docstrings: one contract line per public class and method; `am`'s design-section citations are dropped.

### Review focus candidates (for the plan's Review Focus section)

1. A role name with a path separator or `..` reaching a real bundle outside the root — must fail on the name, before
   any join (T1, T3 rows).
2. A methodology file with CRLF line endings — hashed over raw bytes, so a locked CRLF file still loads; its text is
   newline-translated as in `am`.
3. A symlink inside `methodology/` pointing at a sibling — loads; pointing outside — refused (T3 both).
4. A lock with a duplicate entry whose first entry also fails — the first entry's error wins (order of B5 step 6).
5. `max_attempts = true` in `policy.toml` — refused by strict int (T1 row).

## Out of scope

- Prompt building, dispatch, and the role loading in workflow phases (`am:prompt.py`, `am:dispatch.py`,
  `am:workflow/phases.py`): other cards of S5 and milestone 4.
- Any use case, service, controller change, command, or wiring in `unlit/cli/` or `unlit/bootstrap/`.
- Changing `unlit/infra/files.py`, `pyproject.toml`, the profile, or any guard.
- `am`'s other `tests/roles/` files and their maps.
- Editing any word of the data files.

## Done when

- The 27 files sit under `unlit/modules/workflow/adapters/bundles/`, byte-identical to `am`'s, and are in the built
  wheel.
- `RoleBundleError`, the records and the checks are in `domain/`; `RoleFiles`, `PackagedRoleFiles` and
  `FakeRoleFiles` exist as in B5-B6; T1-T4 pass.
- `docs/project/engine-test-map/test_loader.md` has 37 rows and the five findings.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
