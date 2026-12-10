# RC.12 tests(profile): the profile integration tests run the real code

Card `336c6860`, story SB "Profile and projects onto real code", milestone M09 "Real-code tests".
Parent spec: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on branch `docs/real-code-tests-spec`
(commit `f649c345`), cited below as **P** with section and line. Parent plan: Story B, Task 12, and "The migration
recipe".

## 1. Goal

`tests/modules/profile/application/` drives the profile use cases (`new`, `check`, `explain`) through the
`ProfileController` that `build_app` wires: the real `ProfileService` over the real `TomlProfileFile` over real disk in
the sandbox. `FakeProfileFile`, the old `helpers.py` and the port test that proved the fake are deleted, and
`LEGACY_PROFILE` becomes empty.

Inherited constraints:

- `FakeProfileFile` is a disk fake; its real implementation is `TomlProfileFile(files)` (P 4.4, line 298).
- The real adapter is reached through `App`: `app.profile` is the controller, `app.ports.profile.file` the adapter
  (P 5.2, lines 341-362).
- Paths live under `SANDBOX`; `REPO` is `SANDBOX / "repo"`; a module's `conftest.py` calls `fresh_sandbox()` in an
  autouse fixture; each module has its own `wired(...)` and `controller(...)` in
  `tests/modules/<module>/application/wired.py` that call `wired_app` and keep the keyword names the tables use
  (P 5.3, lines 364-401).
- A test keeps its path, function name and row ids; an assertion on what an own-code fake recorded becomes an
  assertion on the `Result` or on a real read; each id that goes is listed under `Dropped:`; port tests are removed
  (P 7, lines 457-475).
- A failure of the outside world is a real condition in the sandbox (a missing file, an unreadable profile) where no
  edge fake fits (P 3.1, line 85).
- Every test of the touched files runs under 1 s; a slower one is fixed or named (P 8, lines 476-494).

## 2. What `wired.py` provides (observable contract)

File: `tests/modules/profile/application/wired.py` (`xarch where`: support file, integration tier; it may import the
profile controller, `bootstrap/` and `tests/fakes/`).

```python
def wired(files: Mapping[Path, Mapping[str, object] | str] | None = None,
          prompts: Mapping[Path, str] | None = None) -> App: ...
def controller(files: Mapping[Path, Mapping[str, object] | str] | None = None,
               prompts: Mapping[Path, str] | None = None) -> ProfileController: ...
```

- `wired` makes `REPO` (the folder exists after the call), then, for each `files` entry, makes the path's parent
  folders and writes the file: a `Mapping` is written as a TOML document that `tomllib` reads back equal to the
  mapping; a `str` is written byte for byte as UTF-8 (so a text that is not TOML gives a real unreadable profile). For
  each `prompts` entry it makes the parent folders and writes the text as UTF-8. It returns `wired_app()`.
- `controller(files, prompts)` is `wired(files, prompts).profile`.
- The TOML writer is private to `wired.py` (the project has no TOML writer dependency, and none is added). It must
  round-trip every value the three test files use: nested mappings, `int`, `str`, `bool`, lists of `str`, and the
  empty mapping (an empty file). Keys are written quoted, so any key round-trips. A value of another type raises
  `TypeError`.
- Paths in `files` and `prompts` are absolute paths under `SANDBOX`. Nothing is written outside `SANDBOX`.

File: `tests/modules/profile/application/conftest.py`: an autouse fixture that calls `fresh_sandbox()`, the same as
`tests/modules/projects/application/conftest.py`, with a one-line module docstring naming `profile`.

## 3. Behaviour each test proves over the real code

`P` in the test files becomes `REPO / "unlit.toml"`. Relative prompt names inside the documents stay relative; prompt
files are written at `P.parent / <relative>` (so `Path("repo/.unlit/p.md")` becomes `REPO / ".unlit/p.md"`, and
`Path(".unlit/p.md")` or `Path("b.md")` with a bare `P` becomes `REPO / ".unlit/p.md"` / `REPO / "b.md"`).

### `test_new.py`

| id | given | then |
|---|---|---|
| a starter file is written | no file | `Written(P)`; afterwards `P` exists on disk (new assertion: a real read, not weaker) |
| an existing file is kept | `{P: {}}` (an empty file on disk) | `Exists(P)`: the real `open("x")` refusal |
| a folder that is not there is refused | no file; `GONE = SANDBOX / "missing" / "unlit.toml"` | `Refused(<real OSError text>)`, i.e. `Refused(f"[Errno 2] No such file or directory: '{GONE}'")` |

The new-file check keeps the parametrized table; the "file now exists" proof may be a separate standalone test or an
extra assertion inside the table's test for the `Written` row, as long as no id changes.

### `test_check.py`

- `no file gives the defaults`, `a valid file is read`: unchanged expectations.
- `a file that is not TOML is unreadable`: the given becomes a text that is not TOML, and `then` pins tomllib's real
  message. With the current given `"line 3: expected a value"` the real message is
  `"Expected '=' after a key in a key/value pair (at line 1, column 6)"`; the implementer may keep that given or pick
  another not-TOML text, but must pin the exact message the real adapter gives.
- `test_an_invalid_file_names_each_bad_key`: unchanged.
- `test_check_hands_on_the_prompt_text_and_shows_its_hash`: uses `controller(...)` over `REPO / "unlit.toml"` and
  `REPO / ".unlit/p.md"`. The `prompts_read` assertion goes; the prompt text, `sha256` and `bytes` assertions remain and
  prove the read went through real disk.
- `test_every_unreadable_prompt_is_one_problem_under_its_key`: prompt `b.md` at `REPO / "b.md"`; expectation unchanged
  (`a.md`, `c.md` name no file on real disk).
- `test_a_form_problem_is_reported_before_any_prompt_is_read`: `c.md` is not on disk; the result is `Invalid` whose
  problem keys are exactly `["workflow.Bad"]`. That a `names no file: c.md` problem is absent is the proof no prompt was
  read. The `prompts_read` line goes.
- `test_a_profile_without_a_prompt_reads_no_prompt`: no prompt files on disk; the result equals
  `Checked(read_profile(document), True)`. The `prompts_read` line goes.
- `test_the_document_read_is_not_changed`: prompt at `REPO / ".unlit/p.md"`; expectations unchanged.

### `test_explain.py`

Only the import changes, to `tests.modules.profile.application.wired`. No fake state is read today.

### Error paths of `FakeProfileFile` and where they now come from

| Fake refusal | Real condition |
|---|---|
| `ProfileUnreadable(<str>)` | a file on disk that is not TOML; the message is tomllib's |
| `ProfileExists` | a file already on disk at the path |
| `ProfileUnwritable("no such folder")` | a parent folder that does not exist; the message is the `OSError` text |
| `PromptUnreadable` names no file | the prompt file is not on disk |
| `PromptUnreadable` over 32,768 bytes, empty | proved on the real adapter by `tests/modules/profile/adapters/test_toml_profile_file.py` over `prompt_contract.py`; no integration row is required, none is removed |

## 4. Deletions and the guard

- Delete `tests/modules/profile/application/helpers.py`, the folder `tests/modules/profile/application/ports/`
  (with its `__init__.py` and `test_profile_file.py`) and `tests/fakes/fake_profile_file.py`.
- `tests/architecture/test_fakes_are_edges.py`: `LEGACY_PROFILE = ()` (the name stays; `_LEGACY_TUPLES` lists it).
  No `LEGACY_MOCKS` entry belongs to profile.
- `tests/modules/profile/prompt_contract.py`: its module docstring names only `TomlProfileFile` (contract only).
- `grep -rw FakeProfileFile tests unlit` and `grep -rn "profile.application.helpers" tests` find nothing afterwards
  (`tests/scenario/` is not edited; it does not name either today).
- No row of `docs/project/engine-test-map/` names `tests/modules/profile/`; no map edit.

## 5. Ids

Before: `uv run pytest --collect-only -q tests/modules/profile/application` gives 207 ids. After, exactly the nine ids (three read rows, six refused rows; the explore note said six, the collect output says nine and wins)
of `ports/test_profile_file.py` are gone, each listed in the commit body:

```
Dropped: tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_reads_a_prompt_as_the_adapter_does[<id>]: moved to tests/modules/profile/adapters/test_toml_profile_file.py::test_the_adapter_reads_a_prompt_as_the_contract_says[<id>]
Dropped: tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[<id>]: moved to tests/modules/profile/adapters/test_toml_profile_file.py::test_the_adapter_refuses_a_prompt_as_the_contract_says[<id>]
```

one line per param id, with the real ids from the collect output. No other id goes; any new standalone test is an
addition.

## 6. Tests that prove this card

All are integration tier (one `Result` per path, driven through the real controller wired by `build_app`, disk in the
sandbox), except where noted.

1. `test_new.py::test_new[a starter file is written]`, `[an existing file is kept]`,
   `[a folder that is not there is refused]`: the three `new` outcomes `Written`, `Exists`, `Refused` from real disk.
2. `test_check.py::test_check[...]` (three rows) and the six standalone `check` tests: `Checked`, `Unreadable`,
   `Invalid` from real files and real prompt reads.
3. `test_explain.py` (all rows unchanged): `Explained`, `Unknown` through the real wiring.
4. `tests/architecture/test_fakes_are_edges.py::test_every_fake_is_an_edge_or_is_listed_as_still_to_remove`
   (architecture tier, a guard): passes only with `fake_profile_file.py` gone and `LEGACY_PROFILE` empty.
5. `tests/modules/profile/adapters/test_toml_profile_file.py` (unit tier of the adapter, unchanged): keeps the prompt
   contract rows the deleted port test ran.

Recipe step 4 is done on one row per `Result` variant (`Written`, `Exists`, `Refused`, `Checked`, `Unreadable`,
`Invalid`, `Explained`, `Unknown`): flipped, run, seen failing with the real outcome its id names, put back. A row that
passes flipped is fixed in its `given`.

## 7. Checks

- `uv run pytest -q --durations=10 tests/modules/profile/application`: all pass, none over 1 s.
- Collect before/after diff equals the nine `Dropped:` lines.
- `uv run pytest -q tests/architecture`.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Commit: `tests(profile): test_new, test_explain, test_check run the real code` with the `Dropped:` body.

## 8. Out of scope

- `projects` (plan Task 13, sibling card) and every other module's tests.
- `tests/modules/profile/logic/`, `domain/` and `adapters/` tests (beyond leaving them green).
- Any change to `unlit/` (no bug is expected; one found is fixed with a test and written up per the card's rules).
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/` (P 10, line 508).
- The profile `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py`, `guards.dead-code.known`.
- A TOML writer dependency in `pyproject.toml`.
