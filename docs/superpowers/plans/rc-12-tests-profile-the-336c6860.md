# RC.12 tests(profile): the profile integration tests run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/profile/application/` drives `new`, `check` and `explain` through the real `ProfileController` that `build_app` wires (real `ProfileService` over real `TomlProfileFile` over real disk in the sandbox), and `FakeProfileFile`, the old `helpers.py` and the port test that proved the fake are deleted.

**Architecture:** A new support file `tests/modules/profile/application/wired.py` writes the test's profile documents and prompt files into the sandbox (with a small private TOML writer) and returns `wired_app()` from `tests/fakes/edges.py`; an autouse `conftest.py` empties the sandbox before each test. The three use-case test files switch to it; paths move under `REPO`; assertions on the fake's `prompts_read` go and real-disk outcomes stand in. Last, the fake, the helper and the port test are deleted and the guard's `LEGACY_PROFILE` becomes `()`.

**Tech Stack:** Python 3.13, pytest, `tomllib` (stdlib, read side only), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-12-tests-profile-the-336c6860.md` (prepended below, verbatim).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay). The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- `tests/scenario/` is frozen: never edit it. No change to `unlit/` (a bug found is fixed with a test and written up in `docs/project/engine-deviations.md`).
- Never loosen the profile, a guard, a gate or an existing test; never edit `tests/architecture/test_rules.py`.
- A test keeps its path, function name and row ids; each id that goes is listed under `Dropped:` in the commit body; port tests are removed.
- No TOML writer dependency is added to `pyproject.toml`; the writer is private to `wired.py`.
- Paths in `files` and `prompts` are absolute paths under `SANDBOX`; nothing is written outside `SANDBOX`.
- Every test of the touched files runs under 1 s.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Final commit message: `tests(profile): test_new, test_explain, test_check run the real code` with the nine `Dropped:` lines in the body.
- Stop a stuck test with `timeout 300 uv run pytest ...`; never `pkill`/`killall`.

## Review Focus

1. A prompt or document string holding `"`, `\`, a newline, a tab or a non-ASCII letter: the TOML writer must round-trip it exactly, or a test passes or fails for the writer's sake and not the code's. Pinned by `test_wired.py::test_a_document_is_written_as_toml_that_reads_back_equal` (Task 1).
2. A key that is not a bare TOML key (a dot, a space, an empty key): written quoted, it must read back as one key, not a nested table. Pinned in the same round-trip test (Task 1).
3. A value the writer does not support (a `float`, `None`): must raise `TypeError`, never write a wrong file silently. Pinned by `test_wired.py::test_a_value_the_writer_cannot_write_raises_type_error` (Task 1).
4. A path outside `SANDBOX` handed to `wired`: must be refused before anything is written, so a test can never write into the real repository. Pinned by `test_wired.py::test_a_path_outside_the_sandbox_is_refused` (Task 1).
5. A sandbox left by an earlier test (a profile written by a previous row): each test must start empty, or `an existing file is kept` and `a starter file is written` leak into each other. Pinned by the autouse `conftest.py` and by running `test_new` rows in both orders (`test_the_starter_file_is_on_disk_after_new` runs after the `Exists` row in Task 1 and still gets `Written`).

---

## Prepended spec

> The full text of `docs/superpowers/specs/rc-12-tests-profile-the-336c6860.md` follows.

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

---

## File structure

| File | Action | Responsibility |
|---|---|---|
| `tests/modules/profile/application/conftest.py` | create | autouse fixture: `fresh_sandbox()` before each test |
| `tests/modules/profile/application/wired.py` | create | `wired(files, prompts) -> App`, `controller(files, prompts) -> ProfileController`, private TOML writer |
| `tests/modules/profile/application/test_wired.py` | create | the rig's own contract: round-trip, `TypeError`, outside-sandbox refusal (additions only) |
| `tests/modules/profile/application/test_new.py` | modify | import `wired`; `P`, `GONE` in the sandbox; real `Refused` text; new on-disk test |
| `tests/modules/profile/application/test_explain.py` | modify | import from `wired` |
| `tests/modules/profile/application/test_check.py` | modify | import from `wired`; `P` under `REPO`; real tomllib message; `prompts_read` assertions go |
| `tests/modules/profile/application/helpers.py` | delete | replaced by `wired.py` |
| `tests/modules/profile/application/ports/` | delete | port test of the fake (`__init__.py`, `test_profile_file.py`) |
| `tests/fakes/fake_profile_file.py` | delete | the fake of own code |
| `tests/architecture/test_fakes_are_edges.py:82` | modify | `LEGACY_PROFILE = ()` |
| `tests/modules/profile/prompt_contract.py:1-2` | modify | docstring names only `TomlProfileFile` |

Facts the engineer needs (all checked against the code on this branch):

- `tests/fakes/edges.py` exports `SANDBOX`, `REPO` (`SANDBOX / "repo"`, nothing makes it), `fresh_sandbox()`, `wired_app(fakes=None, *, author="alice") -> App`. `App` is `unlit.bootstrap.app.App`; `App.profile` is the `ProfileController`.
- `TomlProfileFile.read` returns `None` for a missing file and raises `ProfileUnreadable(str(error))` on a `tomllib.TOMLDecodeError`; `create` uses `open("x")` (an existing file gives `ProfileExists`; a missing parent folder gives `ProfileUnwritable(str(OSError))`). `read_prompt(root, relative)` reads `root / relative`; the service passes `root = path.parent`.
- `tomllib.loads("line 3: expected a value")` raises with the message `Expected '=' after a key in a key/value pair (at line 1, column 6)` (verified).
- `open(path, "x")` with a missing parent folder gives `[Errno 2] No such file or directory: '<path>'` (verified).
- The service writes `starter_text()` from `unlit/modules/profile/application/logic/starter.py` on `new`.
- `test_every_fake_is_an_edge_or_is_listed_as_still_to_remove` asserts `fake_classes() == set(EDGES) | legacy() | set(BUNDLES)` — an equality, so `LEGACY_PROFILE = ()` and the deletion of `fake_profile_file.py` must land together.
- `xarch where tests/modules/profile/application/wired.py`: support file, integration tier, may import the profile `application/controller.py`, `services/`, `logic/`, `domain/`, `ports/`, `contract/`, `kernel/`, `bootstrap/`, and `tests/fakes/`; test code only from `tests/modules/profile/`. `tests/modules/projects/application/test_wired_edges.py` is the precedent for a rig test beside the use-case tests.

---

### Task 1: `wired.py`, the sandbox conftest, `test_new` and `test_explain` on the real code

**Files:**
- Create: `tests/modules/profile/application/conftest.py`
- Create: `tests/modules/profile/application/wired.py`
- Create: `tests/modules/profile/application/test_wired.py`
- Modify: `tests/modules/profile/application/test_new.py` (whole file)
- Modify: `tests/modules/profile/application/test_explain.py:4`

**Interfaces:**
- Consumes: `tests.fakes.edges.SANDBOX`, `REPO`, `fresh_sandbox()`, `wired_app() -> App`; `unlit.bootstrap.app.App`; `unlit.modules.profile.application.controller.ProfileController`.
- Produces:
  - `tests.modules.profile.application.wired.wired(files: Mapping[Path, Mapping[str, object] | str] | None = None, prompts: Mapping[Path, str] | None = None) -> App`
  - `tests.modules.profile.application.wired.controller(files: Mapping[Path, Mapping[str, object] | str] | None = None, prompts: Mapping[Path, str] | None = None) -> ProfileController`
  - `wired` raises `TypeError` for a value it cannot write as TOML and `ValueError` for a path not under `SANDBOX`, before writing anything for that path.

- [ ] **Step 1: Record the ids before any change**

Run: `uv run pytest --collect-only -q tests/modules/profile/application | grep '::' | sort > /tmp/rc12-ids-before.txt; wc -l < /tmp/rc12-ids-before.txt`
Expected: `207`

- [ ] **Step 2: Write the conftest**

Create `tests/modules/profile/application/conftest.py`:

```python
"""Every test of `profile`'s integration tier starts in an empty sandbox."""
import pytest

from tests.fakes.edges import fresh_sandbox


@pytest.fixture(autouse=True)
def _empty_sandbox() -> None:
    fresh_sandbox()
```

- [ ] **Step 3: Write the failing tests of the rig and of `new`**

Create `tests/modules/profile/application/test_wired.py`:

```python
"""The rig: `wired` writes the test's profile documents and prompts into the sandbox, and nothing outside it."""
import tomllib
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.profile.application.wired import wired

P = REPO / "unlit.toml"

_AWKWARD = {
    "version": 1,
    "a.b": {"": "empty key", "with space": True, "off": False},
    "run": {"max_concurrent": -3, "base_branch": "say \"hi\"\\ now\n\ttab é ü 你 \x01 \x7f"},
    "workflow": {"quick": {"remove": ["spec", "plan"], "steps": []}, "empty": {}},
}


@pytest.mark.parametrize("document", [
    pytest.param({}, id="the empty mapping is an empty file"),
    pytest.param(_AWKWARD, id="nested tables, ints, bools, lists and awkward strings and keys"),
])
def test_a_document_is_written_as_toml_that_reads_back_equal(document):
    wired({P: document})
    assert tomllib.loads(P.read_text(encoding="utf-8")) == document


def test_a_text_is_written_byte_for_byte_and_the_repository_exists():
    text = "line 3: expected a value\r\né"
    wired({P: text}, {REPO / ".unlit/p.md": "Be brief.\n"})
    assert REPO.is_dir()
    assert P.read_bytes() == text.encode("utf-8")
    assert (REPO / ".unlit/p.md").read_bytes() == b"Be brief.\n"


@pytest.mark.parametrize("value", [
    pytest.param(1.5, id="a float"),
    pytest.param(None, id="none"),
])
def test_a_value_the_writer_cannot_write_raises_type_error(value):
    with pytest.raises(TypeError):
        wired({P: {"run": {"x": value}}})


@pytest.mark.parametrize("files, prompts", [
    pytest.param({Path("unlit.toml"): {}}, None, id="a relative profile path"),
    pytest.param({SANDBOX.parent / "elsewhere.toml": {}}, None, id="a profile path beside the sandbox"),
    pytest.param(None, {SANDBOX.parent / "elsewhere.md": "x"}, id="a prompt path beside the sandbox"),
])
def test_a_path_outside_the_sandbox_is_refused(files, prompts):
    with pytest.raises(ValueError, match="writes only under the sandbox"):
        wired(files, prompts)
    assert not (SANDBOX.parent / "elsewhere.toml").exists()
    assert not (SANDBOX.parent / "elsewhere.md").exists()
```

Replace the whole of `tests/modules/profile/application/test_new.py` with:

```python
"""Use case: write a starter profile."""
import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.profile.application.wired import controller
from unlit.modules.profile.application.logic.starter import starter_text
from unlit.modules.profile.contract import Exists, NewProfile, Refused, Written

P = REPO / "unlit.toml"
GONE = SANDBOX / "missing" / "unlit.toml"


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, NewProfile(P), Written(P), id="a starter file is written"),
    pytest.param({P: {}}, NewProfile(P), Exists(P), id="an existing file is kept"),
    pytest.param({}, NewProfile(GONE), Refused(f"[Errno 2] No such file or directory: '{GONE}'"),
                 id="a folder that is not there is refused"),
])
def test_new(given, when, then):
    assert controller(given).new(when) == then


def test_the_starter_file_is_on_disk_after_new():
    controller().new(NewProfile(P))
    assert P.read_text(encoding="utf-8") == starter_text()
```

In `tests/modules/profile/application/test_explain.py` replace line 4:

```python
from tests.modules.profile.application.helpers import controller
```

with:

```python
from tests.modules.profile.application.wired import controller
```

- [ ] **Step 4: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/profile/application/test_wired.py tests/modules/profile/application/test_new.py tests/modules/profile/application/test_explain.py`
Expected: FAIL — collection errors `ModuleNotFoundError: No module named 'tests.modules.profile.application.wired'` in all three files.

- [ ] **Step 5: Write `wired.py`**

Create `tests/modules/profile/application/wired.py`:

```python
"""The profile use cases over the real program, with the test's profile documents and prompt files on disk in the
sandbox."""
import json
from collections.abc import Mapping
from pathlib import Path

from tests.fakes.edges import REPO, SANDBOX, wired_app
from unlit.bootstrap.app import App
from unlit.modules.profile.application.controller import ProfileController


def wired(
    files: Mapping[Path, Mapping[str, object] | str] | None = None, prompts: Mapping[Path, str] | None = None
) -> App:
    """The app `wired_app()` builds, after `REPO` is made and each of `files` and `prompts` is written with its parent
    folders: a mapping in `files` as a TOML document `tomllib` reads back equal to it, a text as its UTF-8 bytes; a
    prompt as its UTF-8 bytes. A path not under `SANDBOX` raises `ValueError`, a value that is not a mapping, `str`,
    `int`, `bool` or list of these raises `TypeError`; both before that path is written."""
    REPO.mkdir(parents=True, exist_ok=True)
    for path, content in (files or {}).items():
        _write(path, content if isinstance(content, str) else _toml(content))
    for path, text in (prompts or {}).items():
        _write(path, text)
    return wired_app()


def controller(
    files: Mapping[Path, Mapping[str, object] | str] | None = None, prompts: Mapping[Path, str] | None = None
) -> ProfileController:
    """The profile controller of `wired(files, prompts)`."""
    return wired(files, prompts).profile


def _write(path: Path, text: str) -> None:
    if not path.is_absolute() or not path.is_relative_to(SANDBOX):
        raise ValueError(f"wired() writes only under the sandbox, not {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def _toml(document: Mapping[str, object]) -> str:
    return "".join(f"{_key(key)} = {_value(value)}\n" for key, value in document.items())


def _key(key: object) -> str:
    if not isinstance(key, str):
        raise TypeError(f"wired() cannot write a {type(key).__name__} key as TOML")
    return _string(key)


def _value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return _string(value)
    if isinstance(value, Mapping):
        return "{" + ", ".join(f"{_key(key)} = {_value(item)}" for key, item in value.items()) + "}"
    if isinstance(value, list | tuple):
        return "[" + ", ".join(_value(item) for item in value) + "]"
    raise TypeError(f"wired() cannot write a {type(value).__name__} as TOML")


def _string(text: str) -> str:
    return json.dumps(text, ensure_ascii=False).replace("\x7f", "\\u007f")
```

Note on `_string`: `json.dumps` writes a double-quoted string whose escapes (`\"`, `\\`, `\n`, `\t`, `\r`, `\b`, `\f`, `\u00XX` for other control characters) are all valid TOML basic-string escapes; DEL (`\x7f`) is the one character TOML forbids raw that JSON leaves raw, hence the `replace`. Mappings are written as single-line inline tables, which TOML allows at any depth.

- [ ] **Step 6: Run them to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/profile/application/test_wired.py tests/modules/profile/application/test_new.py tests/modules/profile/application/test_explain.py`
Expected: PASS, all tests (`test_new` 3 rows + 1, `test_wired` 2 + 1 + 2 + 3, `test_explain` all rows).

- [ ] **Step 7: Flip one row per variant and see the real outcome (recipe step 4)**

For each line below: make the edit, run the command, check the failure shows the named real outcome on the right of `==`, then put the line back exactly as it was.

1. `test_new.py`, row `a starter file is written`: change `Written(P)` to `Exists(P)`. Run `uv run pytest -q "tests/modules/profile/application/test_new.py::test_new[a starter file is written]"`. Expected: FAIL, `Written(path=...)` is the actual value.
2. Row `an existing file is kept`: change `Exists(P)` to `Written(P)`. Run the same command with id `an existing file is kept`. Expected: FAIL, actual `Exists(...)`.
3. Row `a folder that is not there is refused`: change the `Refused(...)` text to `Refused("no such folder")`. Run with that id. Expected: FAIL, actual `Refused(reason="[Errno 2] No such file or directory: '.../missing/unlit.toml'")`.
4. `test_explain.py`, row `a known key is explained`: change `Explained((KEYS[3],))` to `Explained((KEYS[4],))`. Run `uv run pytest -q "tests/modules/profile/application/test_explain.py::test_explain[a known key is explained]"`. Expected: FAIL, actual is `Explained` holding `KEYS[3]`.
5. Row `an unknown key lists the known ones`: change `Unknown("colour", ALL)` to `Explained(())`. Run with that id. Expected: FAIL, actual `Unknown(key='colour', ...)`.

If any flipped row passes, fix its `given` until the flip fails, then put the `then` back.

- [ ] **Step 8: Run the whole profile folder and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/profile && uv run ruff check && uv run xarch check --strict`
Expected: all pass; ruff and xarch report no violation. (`test_check.py` still runs on `helpers.py` and the fake at this point; that is expected.)

- [ ] **Step 9: Commit**

```bash
git add tests/modules/profile/application/conftest.py tests/modules/profile/application/wired.py \
  tests/modules/profile/application/test_wired.py tests/modules/profile/application/test_new.py \
  tests/modules/profile/application/test_explain.py
git commit -m "tests(profile): new and explain run the real code over a sandbox rig"
```

---

### Task 2: `test_check` on the real code

**Files:**
- Modify: `tests/modules/profile/application/test_check.py` (imports, `P`, the `Unreadable` row, four standalone tests)

**Interfaces:**
- Consumes: `tests.modules.profile.application.wired.controller(files, prompts) -> ProfileController` (Task 1); `tests.fakes.edges.REPO`.
- Produces: nothing new.

- [ ] **Step 1: Change the test file to the real rig (this is the failing step)**

In `tests/modules/profile/application/test_check.py`:

Replace the imports and `P` (lines 1-12):

```python
"""Use case: check a profile."""
import copy
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.profile.application.helpers import controller, wired
from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.contract import Checked, CheckProfile, Invalid, Problem, Profile, Unreadable

P = Path("unlit.toml")
```

with:

```python
"""Use case: check a profile."""
import copy
from dataclasses import replace

import pytest

from tests.fakes.edges import REPO
from tests.modules.profile.application.wired import controller
from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.contract import Checked, CheckProfile, Invalid, Problem, Profile, Unreadable

P = REPO / "unlit.toml"
```

Replace the `Unreadable` row:

```python
    pytest.param({P: "line 3: expected a value"}, CheckProfile(P), Unreadable("line 3: expected a value"),
                 id="a file that is not TOML is unreadable"),
```

with:

```python
    pytest.param({P: "line 3: expected a value"}, CheckProfile(P),
                 Unreadable("Expected '=' after a key in a key/value pair (at line 1, column 6)"),
                 id="a file that is not TOML is unreadable"),
```

Replace `test_check_hands_on_the_prompt_text_and_shows_its_hash` with:

```python
def test_check_hands_on_the_prompt_text_and_shows_its_hash():
    result = controller({P: _PROMPTED}, {REPO / ".unlit/p.md": "Be brief.\n"}).check(CheckProfile(P))
    assert isinstance(result, Checked) and result.found
    assert result.profile.task_edits["step"]["changelog"]["prompt"] == {"path": ".unlit/p.md", "text": "Be brief.\n"}
    assert result.profile.as_document()["workflow"]["task"]["step"]["changelog"]["prompt"] == {
        "path": ".unlit/p.md", "sha256": "96fb1c7f068c5ce63e2b45fc4aea602d48d5302be6ca033f3e1f0c7148558a49", "bytes": 10,
    }
```

In `test_every_unreadable_prompt_is_one_problem_under_its_key` replace:

```python
    result = controller({P: document}, {Path("b.md"): "B\n"}).check(CheckProfile(P))
```

with:

```python
    result = controller({P: document}, {REPO / "b.md": "B\n"}).check(CheckProfile(P))
```

Replace `test_a_form_problem_is_reported_before_any_prompt_is_read` with:

```python
def test_a_form_problem_is_reported_before_any_prompt_is_read():
    document = {"workflow": {"Bad": {"verify": False}, "task": {"step": {"c": {"prompt": "c.md"}}}}}
    result = controller({P: document}).check(CheckProfile(P))
    assert isinstance(result, Invalid) and [problem.key for problem in result.problems] == ["workflow.Bad"]
```

Replace `test_a_profile_without_a_prompt_reads_no_prompt` with:

```python
def test_a_profile_without_a_prompt_reads_no_prompt():
    document = {"workflow": {"task": {"verify": False, "step": {"c": {"after": "review"}}}}}
    assert controller({P: document}).check(CheckProfile(P)) == Checked(read_profile(document), True)
```

In `test_the_document_read_is_not_changed` replace:

```python
    result = controller({P: document}, {Path(".unlit/p.md"): "Be brief.\n"}).check(CheckProfile(P))
```

with:

```python
    result = controller({P: document}, {REPO / ".unlit/p.md": "Be brief.\n"}).check(CheckProfile(P))
```

Leave `_DEFAULTS`, `test_check`, `test_an_invalid_file_names_each_bad_key` and `_PROMPTED` as they are.

- [ ] **Step 2: Run it and check every test passes over the real code**

Run: `timeout 300 uv run pytest -q tests/modules/profile/application/test_check.py`
Expected: PASS, all 9 tests (3 table rows + 6 standalone). This change has no separate RED: the old expectation `Unreadable("line 3: expected a value")` against the real adapter would fail, which Step 3 proves by flipping.

Also run: `grep -nE "Path\(|prompts_read|wired\(|import controller, wired" tests/modules/profile/application/test_check.py`
Expected: no output (no bare relative `Path`, no `prompts_read`, no call or import of the old `wired`; the line `from tests.modules.profile.application.wired import controller` is expected and is not matched).

- [ ] **Step 3: Flip one row per variant and see the real outcome (recipe step 4)**

For each line: edit, run, check the actual value, put back exactly.

1. Row `a valid file is read`: change `Checked(replace(_DEFAULTS, max_concurrent=2), True)` to `Checked(_DEFAULTS, True)`. Run `uv run pytest -q "tests/modules/profile/application/test_check.py::test_check[a valid file is read]"`. Expected: FAIL, actual profile has `max_concurrent=2`.
2. Row `a file that is not TOML is unreadable`: change the message back to `Unreadable("line 3: expected a value")`. Run with that id. Expected: FAIL, actual `Unreadable(reason="Expected '=' after a key in a key/value pair (at line 1, column 6)")`.
3. `test_every_unreadable_prompt_is_one_problem_under_its_key`: change the prompt path `REPO / "b.md"` to `REPO / "x.md"`. Run `uv run pytest -q tests/modules/profile/application/test_check.py::test_every_unreadable_prompt_is_one_problem_under_its_key`. Expected: FAIL, actual `Invalid` has a third problem `workflow.quick.step.b.prompt`, `names no file: b.md`.
4. `test_a_form_problem_is_reported_before_any_prompt_is_read`: change `["workflow.Bad"]` to `["workflow.Bad", "workflow.task.step.c.prompt"]`. Run that test. Expected: FAIL, actual keys `['workflow.Bad']` — no prompt was read.

If a flipped line passes, fix its `given`, then put the `then` back.

- [ ] **Step 4: Run the profile folder and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/profile && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no violation.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/profile/application/test_check.py
git commit -m "tests(profile): check runs the real code over real profile and prompt files"
```

---

### Task 3: delete the fake, the helper and the port test; empty `LEGACY_PROFILE`

**Files:**
- Modify: `tests/architecture/test_fakes_are_edges.py:82`
- Modify: `tests/modules/profile/prompt_contract.py:1-2`
- Delete: `tests/fakes/fake_profile_file.py`
- Delete: `tests/modules/profile/application/helpers.py`
- Delete: `tests/modules/profile/application/ports/__init__.py`, `tests/modules/profile/application/ports/test_profile_file.py` (the whole folder)

**Interfaces:**
- Consumes: Tasks 1-2 (no test imports `helpers` or the fake any more).
- Produces: `LEGACY_PROFILE = ()`.

- [ ] **Step 1: Empty `LEGACY_PROFILE` (the failing step)**

In `tests/architecture/test_fakes_are_edges.py` replace line 82:

```python
LEGACY_PROFILE = ("FakeProfileFile",)
```

with:

```python
LEGACY_PROFILE = ()
```

Leave `_LEGACY_TUPLES` as it is (it still lists `LEGACY_PROFILE`).

- [ ] **Step 2: Run the guard to see it fail**

Run: `timeout 300 uv run pytest -q tests/architecture/test_fakes_are_edges.py::test_every_fake_is_an_edge_or_is_listed_as_still_to_remove`
Expected: FAIL — the left set has `'FakeProfileFile'` that the right set lacks.

- [ ] **Step 3: Delete the fake, the helper and the port test**

```bash
git rm tests/fakes/fake_profile_file.py tests/modules/profile/application/helpers.py \
  tests/modules/profile/application/ports/__init__.py tests/modules/profile/application/ports/test_profile_file.py
rm -rf tests/modules/profile/application/ports
```

(`rm -rf` removes only the leftover untracked `__pycache__` in that folder.)

- [ ] **Step 4: Change the contract file's docstring**

In `tests/modules/profile/prompt_contract.py` replace lines 1-2:

```python
"""The cases `ProfileFile.read_prompt` answers alike from `FakeProfileFile` and from `TomlProfileFile`: each row holds
the prompt files under the repository, by relative path, and the path read."""
```

with:

```python
"""The cases `TomlProfileFile.read_prompt` answers as its contract says: each row holds the prompt files under the
repository, by relative path, and the path read."""
```

- [ ] **Step 5: Run the guard and the architecture tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/architecture`
Expected: PASS.

- [ ] **Step 6: Check no name is left behind**

Run: `grep -rw FakeProfileFile tests unlit; grep -rn "profile.application.helpers" tests; grep -rn "fake_profile_file" tests unlit`
Expected: no output.

- [ ] **Step 7: Check the ids that went are exactly the nine port-test ids**

Run:

```bash
uv run pytest --collect-only -q tests/modules/profile/application | grep '::' | sort > /tmp/rc12-ids-after.txt
comm -23 /tmp/rc12-ids-before.txt /tmp/rc12-ids-after.txt
```

Expected: exactly these nine lines and no other:

```
tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_reads_a_prompt_as_the_adapter_does[32768 bytes is a prompt]
tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_reads_a_prompt_as_the_adapter_does[a prompt in a folder is read by its relative path]
tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_reads_a_prompt_as_the_adapter_does[a prompt is its text as it is]
tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[32769 bytes is too big]
tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[a missing file names no file]
tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[a zero-byte prompt is empty]
tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[another file names no file]
tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[spaces, tabs and newlines are empty]
tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[the bytes of the text are counted, not its characters]
```

Then run `comm -13 /tmp/rc12-ids-before.txt /tmp/rc12-ids-after.txt` — expected: only the additions from Task 1 (`test_new.py::test_the_starter_file_is_on_disk_after_new` and the `test_wired.py` ids).

Also run: `uv run pytest --collect-only -q tests/modules/profile/adapters | grep "as_the_contract_says"` — expected: the nine `test_the_adapter_reads_...` / `test_the_adapter_refuses_...` ids with the same param ids, still collected.

- [ ] **Step 8: Check durations**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/profile/application`
Expected: all pass; no listed duration at or over `1.00s`. A slower test is fixed (or, if it cannot be, named in the commit body).

- [ ] **Step 9: Run every gate**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 10: Commit with the `Dropped:` body**

```bash
git add -A tests/architecture/test_fakes_are_edges.py tests/modules/profile/prompt_contract.py \
  tests/fakes/fake_profile_file.py tests/modules/profile/application
git commit -F - <<'EOF'
tests(profile): test_new, test_explain, test_check run the real code

Dropped: tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_reads_a_prompt_as_the_adapter_does[a prompt is its text as it is]: moved to tests/modules/profile/adapters/test_toml_profile_file.py::test_the_adapter_reads_a_prompt_as_the_contract_says[a prompt is its text as it is]
Dropped: tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_reads_a_prompt_as_the_adapter_does[a prompt in a folder is read by its relative path]: moved to tests/modules/profile/adapters/test_toml_profile_file.py::test_the_adapter_reads_a_prompt_as_the_contract_says[a prompt in a folder is read by its relative path]
Dropped: tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_reads_a_prompt_as_the_adapter_does[32768 bytes is a prompt]: moved to tests/modules/profile/adapters/test_toml_profile_file.py::test_the_adapter_reads_a_prompt_as_the_contract_says[32768 bytes is a prompt]
Dropped: tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[a missing file names no file]: moved to tests/modules/profile/adapters/test_toml_profile_file.py::test_the_adapter_refuses_a_prompt_as_the_contract_says[a missing file names no file]
Dropped: tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[another file names no file]: moved to tests/modules/profile/adapters/test_toml_profile_file.py::test_the_adapter_refuses_a_prompt_as_the_contract_says[another file names no file]
Dropped: tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[a zero-byte prompt is empty]: moved to tests/modules/profile/adapters/test_toml_profile_file.py::test_the_adapter_refuses_a_prompt_as_the_contract_says[a zero-byte prompt is empty]
Dropped: tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[spaces, tabs and newlines are empty]: moved to tests/modules/profile/adapters/test_toml_profile_file.py::test_the_adapter_refuses_a_prompt_as_the_contract_says[spaces, tabs and newlines are empty]
Dropped: tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[32769 bytes is too big]: moved to tests/modules/profile/adapters/test_toml_profile_file.py::test_the_adapter_refuses_a_prompt_as_the_contract_says[32769 bytes is too big]
Dropped: tests/modules/profile/application/ports/test_profile_file.py::test_the_fake_refuses_a_prompt_as_the_adapter_does[the bytes of the text are counted, not its characters]: moved to tests/modules/profile/adapters/test_toml_profile_file.py::test_the_adapter_refuses_a_prompt_as_the_contract_says[the bytes of the text are counted, not its characters]
EOF
```

(If the workflow adds a `Plan-Hash` trailer to implement commits, keep it; this body is the part the card requires.)

---

## Self-review against the spec

- §1 goal / §2 `wired.py` contract: Task 1 (`wired`, `controller`, `REPO` made, mapping→TOML, str→bytes, prompts, private writer, `TypeError`, sandbox-only, conftest with `profile` docstring).
- §3 `test_new`: Task 1 Step 3 (`P`, `GONE`, real `Refused` text, on-disk proof as a separate test, ids unchanged). `test_check`: Task 2 (each bullet mapped one to one). `test_explain`: Task 1 Step 3 (import only).
- §3 error-path table: real conditions come from the sandbox (Tasks 1-2); prompt size/empty rows stay on the adapter test (Task 3 Step 7 checks they are still collected).
- §4 deletions, `LEGACY_PROFILE = ()`, `prompt_contract.py` docstring, greps: Task 3 Steps 1-6.
- §5 ids: Task 1 Step 1 records, Task 3 Step 7 diffs, Step 10 lists the nine `Dropped:` lines with the real collected ids.
- §6 recipe step 4 flips: `Written`, `Exists`, `Refused`, `Explained`, `Unknown` in Task 1 Step 7; `Checked`, `Unreadable`, `Invalid` in Task 2 Step 3.
- §7 checks: durations Task 3 Step 8; architecture Step 5; gates Step 9; commit message Step 10.
- §8 out of scope: no task touches `unlit/`, `projects`, `tests/scenario/`, `pyproject.toml`, `test_rules.py` or the map.
- Names: `wired`, `controller`, `REPO`, `SANDBOX`, `starter_text`, `LEGACY_PROFILE` are the same in every task.
<!-- task-pipeline: validated -->
