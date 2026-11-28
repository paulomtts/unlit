# Phase 01: Scaffold — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create the `unlit` repository on xarch's `cli` profile, with the `unlit`/`un` commands, a validated `unlit.toml` repository profile, and the written board contract.

**Architecture:** One module, `profile`, in the layout `xarch init --profile cli` creates: a pure domain that turns a parsed TOML document into a `Profile` or a list of problems, one port for the file, a service and controller per the profile's rings, and `cli/` commands that print a JSON envelope. `bootstrap/` wires it and holds the entry point. Nothing consumes the profile's values in this phase.

**Tech Stack:** Python 3.13, uv (`uv_build` backend), typer, `tomllib` (standard library), pytest, ruff, xarch `v0.4.0`.

**Spec:** `docs/superpowers/specs/2026-11-28-phase-01-scaffold-design.md`

**Who runs what:** Tasks 1 to 6 are implemented by Sonnet subagents, one per task, reviewed in the main session. Task 7 (GitHub, roadmap) is done by the main session, not a subagent.

## Global Constraints

- Python `>=3.13`. Package name `unlit`, flat `unlit/` folder (not `src/`), licence MIT, version `0.1.0`.
- Dev dependencies: `pytest`, `ruff`, `xarch @ git+https://github.com/paulomtts/xarch@v0.4.0`. Runtime dependency: `typer` only.
- Before creating or moving any file, run `uv run xarch where <path>` and follow what it says. Read `AGENTS.md` once it exists.
- Every task ends with all three green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Fix the code, never the check: do not edit `tests/architecture/test_rules.py`, do not add a baseline, do not loosen the profile.
- No `#` comments in `unlit/` or `tests/` (xarch refuses them). Docstrings state a contract only, never a narrative; most code here needs none.
- Absolute imports only. Every public function has a return annotation. Line length 140.
- Domain, logic, ports and contract files may not open files, print, or read the clock, environment or working directory. Domain, ports, services, the controller and adapters hold classes, never public top-level functions. Logic files hold functions.
- Only `bootstrap/` builds a service, a controller or an adapter.
- `docs/roadmap.html` and everything under `docs/superpowers/` already exist and must be kept as they are.
- Do not run `uv tool install`, and do not touch `~/.local`.
- Commits: one per task, on branch `phase-01-scaffold` (Task 1 creates it). Every commit message ends with these two lines:
  ```
  Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01WxuMtJLKwCbXh11dAa6pYX
  ```
- Do not push and do not create the GitHub repository; Task 7 does that.

## Review Focus

Inputs the spec implies and a person will meet. Each has a test in the task named.

1. **A boolean where a number is expected** (`max_concurrent = true`). In Python `True` is an `int`; it must be refused, not read as 1. Task 2.
2. **A scalar where a table is expected** (`run = 3`, `harness.timeouts = 60`). Refused with that key's name, never a crash. Task 2.
3. **Several mistakes in one file.** All are reported in one run, not the first only. Task 2.
4. **A file that exists but cannot be read as a profile**: broken TOML, bytes that are not UTF-8, no permission. Reported as unreadable with the reason, never a traceback. Task 4.
5. **`unlit profile check` given a folder**, or `unlit profile new` into a folder that does not exist. The first reads `unlit.toml` inside it; the second is reported as refused. Tasks 4 and 5.

## File Structure

Created by `xarch init` and `xarch new module profile` (not listed again below): the package folders with their `__init__.py`, `AGENTS.md`, `ruff.toml`, `docs/project/`, `tests/architecture/test_rules.py`.

| File | Holds |
|---|---|
| `pyproject.toml`, `LICENSE`, `README.md`, `.gitignore`, `.github/workflows/ci.yml` | project, licence, CI |
| `unlit/cli/root.py` | the root command and `--version` |
| `unlit/cli/terminal.py` | the JSON envelope: `show`, `fail` |
| `unlit/cli/dependencies.py` | how a command reaches its controller |
| `unlit/cli/commands/profile.py` | `profile check`, `explain`, `new` |
| `unlit/bootstrap/app.py`, `unlit/bootstrap/main.py` | wiring; the entry point |
| `unlit/platform/files.py` | `LocalFiles`: read and create text files |
| `unlit/modules/profile/domain/errors.py` | the module's errors |
| `unlit/modules/profile/domain/published.py` | `Problem`, `Key`, `KEYS`, `Profile` and its validation |
| `unlit/modules/profile/application/ports/profile_file.py` | `ProfileFile` port |
| `unlit/modules/profile/application/logic/starter.py` | the starter file's text |
| `unlit/modules/profile/application/services/profile_service.py` | `ProfileService` |
| `unlit/modules/profile/application/controller.py` | `ProfileController` |
| `unlit/modules/profile/contract/{commands,results,__init__}.py` | commands and Results |
| `unlit/modules/profile/adapters/toml_profile_file.py` | `TomlProfileFile` |
| `tests/fakes/fake_profile_file.py` | `FakeProfileFile` |
| `tests/...` | one test file per subject, mirroring its path |
| `unlit.toml` | this repository's own profile |
| `docs/project/board-contract.md` | the board contract (item 1.5) |

Every folder under `tests/` has an `__init__.py`.

---

### Task 1: Repository, scaffold, `unlit --version`

**Files:**
- Create: `pyproject.toml`, `LICENSE`, `README.md`, `.gitignore`, `.github/workflows/ci.yml`
- Create: `unlit/__init__.py` (empty), then the scaffold by `xarch init`
- Create: `unlit/cli/root.py`, `unlit/bootstrap/app.py`, `unlit/bootstrap/main.py`
- Test: `tests/cli/conftest.py`, `tests/cli/test_root.py`

**Interfaces:**
- Produces: `unlit.cli.root.app: typer.Typer` and `unlit.cli.root.root` (its callback function); `unlit.bootstrap.app.App` (dataclass with `cli: Typer`, `version: str`); `unlit.bootstrap.app.build_app() -> App`; `unlit.bootstrap.main.main() -> None`; the test fixture `client` in `tests/cli/conftest.py`.

- [ ] **Step 1: Start the repository**

In `/home/mtts/Code/unlit` (it holds only `docs/`): `git init -b main`. Write `.gitignore` (`.venv/`, `__pycache__/`, `dist/`, `.pytest_cache/`, `.ruff_cache/`). Commit the existing `docs/` and `.gitignore` on `main` as `docs: roadmap and phase 01 design`. Then `git switch -c phase-01-scaffold`.

- [ ] **Step 2: Write `pyproject.toml`, then scaffold**

```toml
[project]
name = "unlit"
version = "0.1.0"
description = "A dark software factory: a board and a run engine in one tool"
readme = "README.md"
requires-python = ">=3.13"
license = "MIT"
dependencies = ["typer"]

[project.scripts]
unlit = "unlit.bootstrap.main:main"
un = "unlit.bootstrap.main:main"

[build-system]
requires = ["uv_build>=0.9.4,<0.10.0"]
build-backend = "uv_build"

[tool.uv.build-backend]
module-root = ""

[dependency-groups]
dev = ["pytest", "ruff", "xarch @ git+https://github.com/paulomtts/xarch@v0.4.0"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

Write a short `README.md` (what unlit is, in three lines; "phase 01: scaffold") and the MIT `LICENSE` (copyright holder: Paulo Mattos, 2026). Create the empty `unlit/__init__.py`. Then:

```bash
uv sync
uv run xarch init --profile cli --app unlit
uv run xarch check --strict   # Expected: OK: no violations
uv run pytest -q               # Expected: 1 passed
```

`xarch init` appends `[tool.xarch]` to `pyproject.toml`; leave it.

- [ ] **Step 3: Write the failing test**

`tests/cli/conftest.py` — the fixture every rendering test uses. It builds a fresh Typer per test, so commands are tested without `bootstrap/`:

```python
from functools import partial

import pytest
from typer import Typer
from typer.testing import CliRunner

from unlit.cli import root


class _Obj:
    def __init__(self, version: str) -> None:
        self.version = version


@pytest.fixture
def client():
    def build(version: str = "0.0.0"):
        cli = Typer()
        cli.callback()(root.root)
        return partial(CliRunner().invoke, cli, obj=_Obj(version))
    return build
```

`tests/cli/test_root.py`:

```python
def test_the_version_is_shown(client):
    assert "1.2.3" in client(version="1.2.3")(["--version"]).output
```

Run: `uv run pytest tests/cli -q`. Expected: FAIL, `unlit.cli.root` does not exist.

- [ ] **Step 4: Implement**

- `unlit/cli/root.py`: `app = typer.Typer()`; a callback `root(version: bool = typer.Option(False, "--version", callback=..., is_eager=True)) -> None` whose option callback prints `ctx.obj.version` with `typer.echo` and raises `typer.Exit()`. The callback's docstring is the program's help line: `A dark software factory.`
- `unlit/bootstrap/app.py`: `@dataclass class App` with `cli: Typer`, `version: str`; `build_app() -> App` returns `App(cli=root.app, version=importlib.metadata.version("unlit"))`.
- `unlit/bootstrap/main.py`: `main() -> None` builds the app and calls `app.cli(obj=app)`.

- [ ] **Step 5: Verify**

```bash
uv run pytest -q && uv run ruff check && uv run xarch check --strict
uv run unlit --version   # Expected: 0.1.0
uv run un --version      # Expected: 0.1.0
```

- [ ] **Step 6: CI**

`.github/workflows/ci.yml`, on `push` and `pull_request`, `permissions: contents: read`, one job on `ubuntu-latest`: `actions/checkout@v7`, `astral-sh/setup-uv@v10.3.3`, `uv python install 3.13`, `uv sync --locked`, then the steps `uv run ruff check`, `uv run pytest -q`, `uv run xarch check --strict`, and a last step that proves the fresh install:

```bash
set -euo pipefail
uv build
work="$(mktemp -d)"
uv venv --python 3.13 "$work/venv"
uv pip install --python "$work/venv/bin/python" "$PWD/$(ls dist/*.whl)"
"$work/venv/bin/unlit" --version
"$work/venv/bin/un" --version
```

Run that last block locally once; expected: `0.1.0` twice.

- [ ] **Step 7: Commit** (`feat: scaffold on xarch's cli profile, unlit --version`). Include `uv.lock`.

---

### Task 2: The profile's keys and validation

**Files:**
- Run first: `uv run xarch new module profile`
- Create: `unlit/modules/profile/domain/errors.py`, `unlit/modules/profile/domain/published.py`
- Test: `tests/modules/profile/domain/test_published.py`

**Interfaces:**
- Produces, in `domain/errors.py` (plain `Exception` subclasses, each storing its argument on the attribute named):
  - `ProfileInvalid(problems: tuple[Problem, ...])` → `.problems`
  - `ProfileUnreadable(reason: str)` → `.reason`
  - `ProfileUnwritable(reason: str)` → `.reason`
  - `ProfileExists(path: Path)` → `.path`
  - `UnknownKey(name: str)` → `.name`
- Produces, in `domain/published.py`:
  - `Problem(key: str, message: str)` — frozen dataclass
  - `Key(name: str, type: str, default: str, accepts: str, meaning: str)` — frozen dataclass
  - `KEYS: tuple[Key, ...]` — one `Key` per row of the table below, in that order
  - `Profile` — frozen dataclass, fields and defaults below, with `Profile.from_document(document: Mapping[str, object]) -> Profile` (classmethod; raises `ProfileInvalid`) and `as_document(self) -> dict[str, object]`

`errors.py` must not import `published.py` at run time (annotate `problems` as `tuple`); `published.py` imports `errors.py`.

**The keys (version 1).** Every key is optional.

| `Key.name` | `Profile` field | Type | Default | Accepted |
|---|---|---|---|---|
| `version` | `version: int` | integer | `1` | exactly `1` |
| `run.base_branch` | `base_branch: str \| None` | string | `None` (the repository's default branch) | not empty |
| `run.max_concurrent` | `max_concurrent: int` | integer | `4` | 1 or more |
| `run.isolation` | `isolation: str` | string | `"auto"` | `auto`, `bwrap`, `unshare`, `none` |
| `verify.commands` | `verify_commands: tuple[str, ...]` | list of strings | `()` | each not empty |
| `harness.timeout` | `harness_timeout: int \| None` | integer | `None` (the engine's default) | 60 to 86400 |
| `harness.timeouts.<phase>` | `harness_timeouts: tuple[tuple[str, int], ...]` | integer per phase name | `()` | 60 to 86400; sorted by phase name |
| `docs.specs` | `specs_dir: str` | string | `"docs/superpowers/specs"` | not empty, not an absolute path |
| `docs.plans` | `plans_dir: str` | string | `"docs/superpowers/plans"` | not empty, not an absolute path |

Phase names under `harness.timeouts` are not checked against a list: the workflow that owns them arrives in phase 03.

**Rules of `from_document`:**
- It collects every problem and raises `ProfileInvalid` once with all of them; it never stops at the first.
- `Problem.key` is the dotted path of the offending key: `run.max_concurrent`, `harness.timeouts.implement`, `colour`, `run.colour`, or `run` when `run` is not a table.
- `Problem.message` says what is accepted (the `accepts` wording of the key), or that the key is not a key of the profile. Exact wording is yours.
- A `bool` is never an integer. A float is never an integer.
- `as_document()` returns the nested shape of the file with every key present, `None` where unset: `{"version": 1, "run": {"base_branch": None, "max_concurrent": 4, "isolation": "auto"}, "verify": {"commands": []}, "harness": {"timeout": None, "timeouts": {}}, "docs": {"specs": "...", "plans": "..."}}`.

- [ ] **Step 1: Write the failing tests** in `tests/modules/profile/domain/test_published.py`

```python
import pytest

from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.published import KEYS, Profile

FULL = {
    "version": 1,
    "run": {"base_branch": "main", "max_concurrent": 2, "isolation": "bwrap"},
    "verify": {"commands": ["uv run pytest", "uv run ruff check"]},
    "harness": {"timeout": 1800, "timeouts": {"review": 600, "implement": 5400}},
    "docs": {"specs": "specs", "plans": "plans"},
}


def test_an_empty_document_is_the_defaults():
    assert Profile.from_document({}) == Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
    )


def test_every_key_is_read():
    assert Profile.from_document(FULL) == Profile(
        version=1, base_branch="main", max_concurrent=2, isolation="bwrap",
        verify_commands=("uv run pytest", "uv run ruff check"), harness_timeout=1800,
        harness_timeouts=(("implement", 5400), ("review", 600)), specs_dir="specs", plans_dir="plans",
    )


@pytest.mark.parametrize("document, refused", [
    pytest.param({"version": 2}, ["version"], id="another version is refused"),
    pytest.param({"colour": "red"}, ["colour"], id="an unknown top-level key is refused"),
    pytest.param({"run": {"colour": "red"}}, ["run.colour"], id="an unknown key of a table is refused"),
    pytest.param({"run": 3}, ["run"], id="a number where a table belongs is refused"),
    pytest.param({"run": {"base_branch": ""}}, ["run.base_branch"], id="an empty branch name is refused"),
    pytest.param({"run": {"max_concurrent": 0}}, ["run.max_concurrent"], id="zero stories at once is refused"),
    pytest.param({"run": {"max_concurrent": True}}, ["run.max_concurrent"], id="a boolean is not a number"),
    pytest.param({"run": {"max_concurrent": "4"}}, ["run.max_concurrent"], id="a number written as text is refused"),
    pytest.param({"run": {"isolation": "docker"}}, ["run.isolation"], id="an isolation the engine lacks is refused"),
    pytest.param({"verify": {"commands": "uv run pytest"}}, ["verify.commands"], id="one command not in a list is refused"),
    pytest.param({"verify": {"commands": ["ok", ""]}}, ["verify.commands"], id="an empty command is refused"),
    pytest.param({"harness": {"timeout": 59}}, ["harness.timeout"], id="a timeout under a minute is refused"),
    pytest.param({"harness": {"timeout": 86401}}, ["harness.timeout"], id="a timeout over a day is refused"),
    pytest.param({"harness": {"timeout": 1800.5}}, ["harness.timeout"], id="a fraction of a second is refused"),
    pytest.param({"harness": {"timeouts": 60}}, ["harness.timeouts"], id="one number for every phase is refused"),
    pytest.param({"harness": {"timeouts": {"implement": 5}}}, ["harness.timeouts.implement"], id="a phase's timeout is held to the same range"),
    pytest.param({"docs": {"specs": "/abs"}}, ["docs.specs"], id="an absolute docs folder is refused"),
    pytest.param({"docs": {"plans": ""}}, ["docs.plans"], id="an empty docs folder is refused"),
    pytest.param({"version": 2, "run": {"isolation": "x"}, "colour": 1}, ["version", "run.isolation", "colour"],
                 id="every problem is reported at once"),
])
def test_from_document_refuses(document, refused):
    with pytest.raises(ProfileInvalid) as caught:
        Profile.from_document(document)
    assert sorted(p.key for p in caught.value.problems) == sorted(refused)


def test_a_refusal_says_what_is_accepted():
    with pytest.raises(ProfileInvalid) as caught:
        Profile.from_document({"harness": {"timeout": 5}})
    assert "60" in caught.value.problems[0].message and "86400" in caught.value.problems[0].message


def test_the_boundaries_of_a_timeout_are_accepted():
    assert Profile.from_document({"harness": {"timeout": 60, "timeouts": {"a": 86400}}}).harness_timeouts == (("a", 86400),)


def test_as_document_has_every_key():
    assert Profile.from_document({}).as_document() == {
        "version": 1,
        "run": {"base_branch": None, "max_concurrent": 4, "isolation": "auto"},
        "verify": {"commands": []},
        "harness": {"timeout": None, "timeouts": {}},
        "docs": {"specs": "docs/superpowers/specs", "plans": "docs/superpowers/plans"},
    }


def test_every_key_is_listed_once():
    assert [k.name for k in KEYS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans",
    ]
```

- [ ] **Step 2: Run** `uv run pytest tests/modules/profile/domain -q`. Expected: FAIL on import.
- [ ] **Step 3: Implement** `errors.py` and `published.py` to the Interfaces block. Private helper methods on `Profile` are fine; public top-level functions are not.
- [ ] **Step 4: Verify** `uv run pytest -q && uv run ruff check && uv run xarch check --strict`. Expected: all pass.
- [ ] **Step 5: Commit** (`feat: unlit.toml keys and validation`).

---

### Task 3: The three use cases

**Files:**
- Create: `unlit/modules/profile/application/ports/profile_file.py`
- Create: `unlit/modules/profile/application/logic/starter.py`
- Create: `unlit/modules/profile/application/services/profile_service.py`
- Modify: `unlit/modules/profile/application/controller.py` (the scaffold's stub)
- Create: `unlit/modules/profile/contract/commands.py`, `contract/results.py`; modify `contract/__init__.py`
- Create: `tests/fakes/fake_profile_file.py`, `tests/modules/profile/application/helpers.py`
- Test: `tests/modules/profile/application/test_check.py`, `test_explain.py`, `test_new.py`, `tests/modules/profile/application/logic/test_starter.py`

**Interfaces:**
- Consumes: Task 2's `Profile`, `Key`, `KEYS`, `Problem` and errors.
- Produces:
  - Port `ProfileFile` (a `Protocol`): `read(self, path: Path) -> Mapping[str, object] | None` (`None` when no file is there; raises `ProfileUnreadable`); `create(self, path: Path, text: str) -> None` (raises `ProfileExists`, `ProfileUnwritable`).
  - `starter_text() -> str` in `logic/starter.py`.
  - `ProfileService(file: ProfileFile)`: `check(path: Path) -> tuple[Profile, bool]` (the profile, and whether a file was found); `explain(key: str | None) -> tuple[Key, ...]` (raises `UnknownKey`); `new(path: Path) -> Path`.
  - Contract commands (frozen dataclasses): `CheckProfile(path: Path)`, `ExplainProfile(key: str | None)`, `NewProfile(path: Path)`.
  - Contract Results (frozen dataclasses and unions):
    - `Checked(profile: Profile, found: bool)`, `Invalid(problems: tuple[Problem, ...])`, `Unreadable(reason: str)`; `CheckResult = Checked | Invalid | Unreadable`
    - `Explained(keys: tuple[Key, ...])`, `Unknown(key: str, known: tuple[str, ...])`; `ExplainResult = Explained | Unknown`
    - `Written(path: Path)`, `Exists(path: Path)`, `Refused(reason: str)`; `NewResult = Written | Exists | Refused`
  - `contract/__init__.py` re-exports all of the above plus `Profile`, `Key`, `Problem` from `domain/published.py`, and lists them in `__all__`.
  - `ProfileController(service: ProfileService)`: `check(cmd: CheckProfile) -> CheckResult`, `explain(cmd: ExplainProfile) -> ExplainResult`, `new(cmd: NewProfile) -> NewResult`. It maps each error to its variant; `Unknown.known` is every `Key.name` of `KEYS`.
  - `FakeProfileFile(files: Mapping[Path, Mapping[str, object] | str] | None = None)`: a path mapped to a mapping is a readable file with that document; a path mapped to a `str` raises `ProfileUnreadable(that string)` on `read`; `create` raises `ProfileExists` for a path it holds, raises `ProfileUnwritable("no such folder")` when `path.parent.name == "missing"`, and otherwise stores the text in `self.created[path]`.
  - `controller(files=None) -> ProfileController` in `tests/modules/profile/application/helpers.py`, building the real service around the fake.

**Rules:**
- `explain(None)` returns all of `KEYS`. `explain("run")` returns every key whose name is `run` or starts with `run.`; so `explain("harness.timeouts")` returns the one per-phase key. No match raises `UnknownKey`.
- The starter text is a valid profile: `version = 1`, `[run]` with `max_concurrent = 4` and `isolation = "auto"`, `[verify]` with `commands = []` under a TOML comment line saying these are the commands a run must pass, in order, and `[docs]` with both default folders.

- [ ] **Step 1: Write the failing tests**

`tests/modules/profile/application/test_check.py`:

```python
"""Use case: check a profile."""
from pathlib import Path

import pytest

from tests.modules.profile.application.helpers import controller
from unlit.modules.profile.contract import Checked, CheckProfile, Invalid, Profile, Unreadable

P = Path("unlit.toml")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, CheckProfile(P), Checked(Profile.from_document({}), False), id="no file gives the defaults"),
    pytest.param({P: {"run": {"max_concurrent": 2}}}, CheckProfile(P),
                 Checked(Profile.from_document({"run": {"max_concurrent": 2}}), True), id="a valid file is read"),
    pytest.param({P: "line 3: expected a value"}, CheckProfile(P), Unreadable("line 3: expected a value"),
                 id="a file that is not TOML is unreadable"),
])
def test_check(given, when, then):
    assert controller(given).check(when) == then


def test_an_invalid_file_names_each_bad_key():
    result = controller({P: {"colour": 1, "run": {"isolation": "x"}}}).check(CheckProfile(P))
    assert isinstance(result, Invalid) and sorted(p.key for p in result.problems) == ["colour", "run.isolation"]
```

`tests/modules/profile/application/test_explain.py`:

```python
"""Use case: explain the profile's keys."""
import pytest

from tests.modules.profile.application.helpers import controller
from unlit.modules.profile.contract import Explained, ExplainProfile, Unknown

ALL = ("version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
       "harness.timeouts.<phase>", "docs.specs", "docs.plans")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, ExplainProfile("colour"), Unknown("colour", ALL), id="an unknown key lists the known ones"),
])
def test_explain(given, when, then):
    assert controller(given).explain(when) == then


@pytest.mark.parametrize("key, names", [
    pytest.param(None, list(ALL), id="no key explains them all"),
    pytest.param("run", ["run.base_branch", "run.max_concurrent", "run.isolation"], id="a table explains its keys"),
    pytest.param("run.isolation", ["run.isolation"], id="a key explains itself"),
    pytest.param("harness.timeouts", ["harness.timeouts.<phase>"], id="the per-phase table explains its one key"),
])
def test_the_keys_asked_for_are_explained(key, names):
    result = controller().explain(ExplainProfile(key))
    assert isinstance(result, Explained) and [k.name for k in result.keys] == names
```

`tests/modules/profile/application/test_new.py`:

```python
"""Use case: write a starter profile."""
from pathlib import Path

import pytest

from tests.modules.profile.application.helpers import controller
from unlit.modules.profile.contract import Exists, NewProfile, Refused, Written

P = Path("unlit.toml")
GONE = Path("missing/unlit.toml")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, NewProfile(P), Written(P), id="a starter file is written"),
    pytest.param({P: {}}, NewProfile(P), Exists(P), id="an existing file is kept"),
    pytest.param({}, NewProfile(GONE), Refused("no such folder"), id="a folder that is not there is refused"),
])
def test_new(given, when, then):
    assert controller(given).new(when) == then
```

`tests/modules/profile/application/logic/test_starter.py`:

```python
import tomllib

from unlit.modules.profile.application.logic.starter import starter_text
from unlit.modules.profile.domain.published import Profile


def test_the_starter_is_a_valid_profile_with_the_defaults():
    assert Profile.from_document(tomllib.loads(starter_text())) == Profile.from_document({})
```

- [ ] **Step 2: Run** `uv run pytest tests/modules/profile/application -q`. Expected: FAIL on import.
- [ ] **Step 3: Implement** to the Interfaces block, in this order: contract, port, logic, service, controller, fake, helper. A service or controller method must do more than forward one call (xarch reports a pass-through); the shapes above already do.
- [ ] **Step 4: Verify** `uv run pytest -q && uv run ruff check && uv run xarch check --strict`.
- [ ] **Step 5: Commit** (`feat: check, explain and new use cases of the profile`).

---

### Task 4: Reading and writing the real file

**Files:**
- Create: `unlit/platform/files.py`
- Create: `unlit/modules/profile/adapters/toml_profile_file.py`
- Test: `tests/modules/profile/adapters/test_toml_profile_file.py`

**Interfaces:**
- Consumes: Task 2's errors. The adapter fills Task 3's `ProfileFile` port by shape; it does not import the port.
- Produces:
  - `LocalFiles` in `platform/files.py`: `read_text(self, path: Path) -> str | None` (UTF-8; `None` when the file is not there; `path / "unlit.toml"` is not its business); `create_text(self, path: Path, text: str) -> bool` (creates exclusively, mode `"x"`; `False` when the file exists). Other `OSError`s and `UnicodeDecodeError` propagate.
  - `TomlProfileFile(files: LocalFiles)` in `adapters/toml_profile_file.py`: `read(path) -> Mapping[str, object] | None`; `create(path, text) -> None`.

**Rules of the adapter:**
- `read`: `None` from the client stays `None`. `tomllib.TOMLDecodeError`, `UnicodeDecodeError` and `OSError` each become `ProfileUnreadable` carrying the original message.
- `create`: `False` from the client becomes `ProfileExists(path)`; an `OSError` becomes `ProfileUnwritable` carrying the original message.

- [ ] **Step 1: Write the failing tests**

The adapter is tested against the real client on `tmp_path` (the client itself has no test tier):

```python
from pathlib import Path

import pytest

from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
from unlit.modules.profile.domain.errors import ProfileExists, ProfileUnreadable, ProfileUnwritable
from unlit.platform.files import LocalFiles


def adapter() -> TomlProfileFile:
    return TomlProfileFile(LocalFiles())


def test_toml_is_read_as_a_document(tmp_path: Path):
    (tmp_path / "unlit.toml").write_text('version = 1\n[run]\nisolation = "none"\n', encoding="utf-8")
    assert adapter().read(tmp_path / "unlit.toml") == {"version": 1, "run": {"isolation": "none"}}


def test_a_file_that_is_not_there_is_none(tmp_path: Path):
    assert adapter().read(tmp_path / "unlit.toml") is None


@pytest.mark.parametrize("content", [
    pytest.param(b"version = ", id="broken TOML is unreadable"),
    pytest.param(b"\xff\xfe\x00", id="bytes that are not UTF-8 are unreadable"),
])
def test_read_refuses(tmp_path: Path, content: bytes):
    (tmp_path / "unlit.toml").write_bytes(content)
    with pytest.raises(ProfileUnreadable):
        adapter().read(tmp_path / "unlit.toml")


def test_a_folder_in_place_of_the_file_is_unreadable(tmp_path: Path):
    with pytest.raises(ProfileUnreadable):
        adapter().read(tmp_path)


def test_a_new_file_holds_the_text(tmp_path: Path):
    adapter().create(tmp_path / "unlit.toml", "version = 1\n")
    assert (tmp_path / "unlit.toml").read_text(encoding="utf-8") == "version = 1\n"


def test_an_existing_file_is_never_overwritten(tmp_path: Path):
    (tmp_path / "unlit.toml").write_text("mine", encoding="utf-8")
    with pytest.raises(ProfileExists):
        adapter().create(tmp_path / "unlit.toml", "version = 1\n")
    assert (tmp_path / "unlit.toml").read_text(encoding="utf-8") == "mine"


def test_a_folder_that_is_not_there_is_unwritable(tmp_path: Path):
    with pytest.raises(ProfileUnwritable):
        adapter().create(tmp_path / "missing" / "unlit.toml", "version = 1\n")
```

- [ ] **Step 2: Run** `uv run pytest tests/modules/profile/adapters -q`. Expected: FAIL on import.
- [ ] **Step 3: Implement** both files.
- [ ] **Step 4: Verify** `uv run pytest -q && uv run ruff check && uv run xarch check --strict`. If xarch reports the test for building an adapter or for a tier import, follow its `fix:` line rather than this plan's test shape, and say so in your report.
- [ ] **Step 5: Commit** (`feat: read and create unlit.toml on disk`).

---

### Task 5: The `profile` commands, wired

**Files:**
- Create: `unlit/cli/terminal.py`, `unlit/cli/dependencies.py`, `unlit/cli/commands/profile.py`
- Modify: `unlit/bootstrap/app.py`, `tests/cli/conftest.py`
- Create: `unlit.toml`
- Modify: `README.md`, `.github/workflows/ci.yml`
- Test: `tests/cli/commands/test_profile.py`

**Interfaces:**
- Consumes: `ProfileController` and the contract of Task 3; `TomlProfileFile`, `LocalFiles` of Task 4; `root.app`, `App`, the `client` fixture of Task 1.
- Produces:
  - `show(data: object, *, pretty: bool) -> None` — prints `{"ok": true, "data": data}`.
  - `fail(type: str, message: str, *, pretty: bool, **more: object) -> None` — prints `{"ok": false, "error": {"type": type, "message": message, **more}}` and raises `typer.Exit(1)`.
  - Both print one line by default and `indent=2` under `--pretty`.
  - `profile_controller(ctx: typer.Context) -> ProfileController` — returns `ctx.obj.profile`.
  - `unlit/cli/commands/profile.py`: `app = typer.Typer()` with commands `check`, `explain`, `new`.
  - `App` gains `profile: ProfileController`; `build_app()` builds `ProfileController(ProfileService(TomlProfileFile(LocalFiles())))` and adds the group to `root.app` under the name `profile`.
  - The `client` fixture becomes `build(profile: ProfileController | None = None, version: str = "0.0.0")`, and its Typer also has the `profile` group.

**The commands.** Each takes `--pretty`.

| Command | Calls | On success prints `data` | On failure |
|---|---|---|---|
| `unlit profile check [PATH]` | `check(CheckProfile(path))` | `{"path": str(path), "found": bool, "profile": profile.as_document()}` | `Invalid` → type `ProfileInvalid`, a message that counts the problems and names the file, and `problems: [{"key", "message"}, ...]`; `Unreadable` → type `ProfileUnreadable`, the reason |
| `unlit profile explain [KEY]` | `explain(ExplainProfile(key))` | `{"keys": [{"name", "type", "default", "accepts", "meaning"}, ...]}` | `Unknown` → type `UnknownKey`, a message naming the key and listing the known ones |
| `unlit profile new [PATH]` | `new(NewProfile(path))` | `{"path": str(path)}` | `Exists` → type `ProfileExists`, a message saying the file was kept; `Refused` → type `ProfileUnwritable`, the reason |

`PATH` defaults to `unlit.toml`. When `PATH` is an existing folder, both `check` and `new` use `PATH / "unlit.toml"`.

- [ ] **Step 1: Write the failing tests** in `tests/cli/commands/test_profile.py`. A rendering test asserts only what is shown, never an exit code, and its controller is a `Mock`:

```python
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.profile.contract import (
    Checked, Exists, Explained, Invalid, Key, Problem, Profile, Refused, Unknown, Unreadable, Written,
)

A_KEY = Key("run.isolation", "string", "auto", "auto, bwrap, unshare, none", "how a harness is fenced in")


@pytest.mark.parametrize("result, shown", [
    pytest.param(Checked(Profile.from_document({}), False), '"found": false', id="defaults say no file was found"),
    pytest.param(Checked(Profile.from_document({}), True), '"max_concurrent": 4', id="a checked profile shows its values"),
    pytest.param(Invalid((Problem("run.colour", "is not a key of the profile"),)), '"key": "run.colour"',
                 id="an invalid profile shows each bad key"),
    pytest.param(Invalid((Problem("a", "x"), Problem("b", "y"))), '"type": "ProfileInvalid"', id="an invalid profile is an error"),
    pytest.param(Unreadable("line 3: expected a value"), "line 3: expected a value", id="an unreadable file shows the reason"),
])
def test_check(client, result, shown):
    assert shown in client(Mock(check=lambda cmd: result))(["profile", "check"]).output


@pytest.mark.parametrize("result, shown", [
    pytest.param(Explained((A_KEY,)), '"accepts": "auto, bwrap, unshare, none"', id="a key shows what it accepts"),
    pytest.param(Unknown("colour", ("version", "run.isolation")), "run.isolation", id="an unknown key shows the known ones"),
])
def test_explain(client, result, shown):
    assert shown in client(Mock(explain=lambda cmd: result))(["profile", "explain"]).output


@pytest.mark.parametrize("result, shown", [
    pytest.param(Written(Path("unlit.toml")), '"path": "unlit.toml"', id="a written file shows its path"),
    pytest.param(Exists(Path("unlit.toml")), '"type": "ProfileExists"', id="an existing file is reported as kept"),
    pytest.param(Refused("no such folder"), "no such folder", id="a refused write shows the reason"),
])
def test_new(client, result, shown):
    assert shown in client(Mock(new=lambda cmd: result))(["profile", "new"]).output


def test_output_is_one_line_unless_pretty(client):
    run = client(Mock(check=lambda cmd: Checked(Profile.from_document({}), False)))
    assert run(["profile", "check"]).output.count("\n") == 1 and run(["profile", "check", "--pretty"]).output.count("\n") > 1


def test_a_folder_is_read_as_its_profile_file(client, tmp_path: Path):
    asked = []
    client(Mock(check=lambda cmd: asked.append(cmd.path) or Unreadable("x")))(["profile", "check", str(tmp_path)])
    assert asked == [tmp_path / "unlit.toml"]
```

- [ ] **Step 2: Run** `uv run pytest tests/cli -q`. Expected: FAIL.
- [ ] **Step 3: Implement** `terminal.py`, `dependencies.py`, `commands/profile.py`; extend `bootstrap/app.py` and the `client` fixture.
- [ ] **Step 4: Write this repository's own `unlit.toml`**

```toml
version = 1

[run]
base_branch = "main"

[verify]
commands = ["uv run pytest -q", "uv run ruff check", "uv run xarch check --strict"]
```

- [ ] **Step 5: Verify, end to end**

```bash
uv run pytest -q && uv run ruff check && uv run xarch check --strict
uv run unlit profile check --pretty          # ok true, found true, the three commands
uv run un profile explain run.isolation      # one key
d="$(mktemp -d)"; uv run unlit profile new "$d"; echo "exit $?"   # ok true, exit 0
uv run unlit profile new "$d"; echo "exit $?"                     # ProfileExists, exit 1
echo 'colour = 1' > "$d/unlit.toml"; uv run unlit profile check "$d"; echo "exit $?"   # ProfileInvalid, exit 1
```

Add to the last CI step, after the two `--version` lines: `"$work/venv/bin/unlit" profile check` (run from the repository root, so it checks the file of Step 4).

- [ ] **Step 6: README.** Add a short "Repository profile" section: the example file from the spec, the three commands, and the precedence line (a flag beats the profile, the profile beats the built-in default).
- [ ] **Step 7: Commit** (`feat: unlit profile check, explain and new`).

---

### Task 6: The board contract (roadmap item 1.5)

**Files:**
- Create: `docs/project/board-contract.md`

A document, no code. Sources, read-only, in `/home/mtts/Code/agent-manager`: `src/agent_manager/board.py` (the six operations, `BoardError`, `BoardComment`, `write_lock`), `src/agent_manager/models.py` (`Card`, `CardNode`), `tests/conftest.py` (`FakeBoard`, its `writes` record and what it refuses).

- [ ] **Step 1: Write the contract.** One page, plain words, these sections:
  1. **What this is for:** the six things the run engine asks of the board, so phase 03 can build against a fake while phase 02 ports the board. The interface and fake are roadmap item 3.7; this page is their source.
  2. **The records:** the fields of a card (`id`, `title`, `status`, `parent_id`, `description`, `blocked_by`, `created_at`), of a tree node (a card without `parent_id`, plus `children`), and of a comment (`id`, `body`, `author`), each with its type and whether it may be absent. State that unknown extra fields are ignored and that `status` is the board's vocabulary, with `blocked` derived, never stored.
  3. **The six operations**, one table: `show(card_id)`, `tree(card_id)`, `roots()`, `set_status(card_id, status)`, `comment_add(card_id, body, author)`, `comment_list(card_id)`; for each: inputs, what comes back, when it fails. Copy the facts from `board.py`: `tree` answers exactly one root; an empty board gives an empty list of roots; `set_status` returns the card and is safe to repeat; `comment_add` returns the comment's id; `comment_list` is oldest first and includes every author.
  4. **The one error:** `BoardError`, what it carries today (`message`, `argv`, `exit_code`, `error_type`), and which of those only make sense for a command-line board (to be decided in 3.7).
  5. **Writes are serialized:** `set_status` and a rollup's read-modify-write happen under one per-project lock; reads and comments take none.
  6. **What the fake must do:** hold cards and comments in memory, record each successful write in order as `("set_status", card_id, status)` or `("comment_add", card_id, body, author)`, and not record a refused write.
- [ ] **Step 2: Check it against the source.** For each of the six operations, name the line of `board.py` that proves each sentence; fix any that has none. Report anything in `board.py` the outline above gets wrong, rather than copying the outline.
- [ ] **Step 3: Verify** `uv run xarch check --strict` still passes (a new file under `docs/project/` must not trip it).
- [ ] **Step 4: Commit** (`docs: the board contract the engine is built against`).

---

### Task 7: Publish and close the phase (main session)

- [ ] **Step 1:** Review the whole branch against the spec's "Done when".
- [ ] **Step 2:** With the maintainer's go-ahead: `gh repo create paulomtts/unlit --private --source . --remote origin`, push `main` and `phase-01-scaffold`, open a pull request, watch CI to green.
- [ ] **Step 3:** In `docs/roadmap.html`, set items 1.1, 1.3, 1.4 and 1.5 to `done`, bump `draft`, republish the artifact.
- [ ] **Step 4:** Before phases 02 and 03 start: report which model each `am` role is set to.
