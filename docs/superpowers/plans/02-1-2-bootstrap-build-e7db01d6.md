# 02.1.2 bootstrap: build the app from settings — spec

Card `e7db01d6`, story 1 (Foundations) of phase 02, after `03f46c91` (02.1.1, the acceptance tier). Parent design:
`docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited below as *design*, by section and line).

## Intent

`bootstrap/` reads the environment once, into a settings object, and builds the app from it:
`build_app(settings)`. The one setting this card introduces is the data folder, `$XDG_DATA_HOME/unlit`
(default `~/.local/share/unlit`), where later subtasks put `unlit.db` and `docs/`. `main` builds the
settings from the process environment; acceptance tests build them from a temporary folder through one
shared fixture. Each `build_app` call builds its own command tree, instead of adding `profile` again to a
module-level `Typer` every time (`unlit/bootstrap/app.py:21-24`, `unlit/cli/root.py:3,12`).

Nothing reads the data folder yet. This card only settles where it is and how it gets to the app.

## Inherited constraints

| Constraint | Source |
|---|---|
| `bootstrap/` reads the environment once (`XDG_DATA_HOME`, `HOME`, the comment author) into a settings object and builds the app from it: `build_app(settings)`; tests build it with a temporary folder | design, Decisions > Shape, l. 116-117 |
| Store location `$XDG_DATA_HOME/unlit/unlit.db` (default `~/.local/share/unlit/unlit.db`), `docs/` beside it; `brd`'s own data is never read or written | design, Decisions > Shape, l. 111-112 |
| The environment is never read outside `bootstrap/` and `platform/` | design, Anti-goals, l. 60-61; profile `never.environment` / `ambient`, `architecture/unlit/unlit.yaml:208-218` |
| No loosening: no baseline, no dropped guard, no part made untested | design, Anti-goals, l. 58-59 |
| Each subtask passes `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` alone | design, Constraints, l. 67-71 |
| No `#` comments in `unlit/` or `tests/`; tests sit in the tier their folder gives them | design, Constraints, l. 65-66 |
| No new runtime dependency | design, Constraints, l. 72 |
| The target shape: `bootstrap/settings.py` holding `Settings` with `Settings.from_env()`, `build_app(settings: Settings) -> App`, `cli = Typer()` inside `build_app`, `main` calling `build_app(Settings.from_env())`. The page's code is an example; this spec follows it except that `from_env` takes the environment mapping (outcomes 1 and 4) | `docs/project/architecture.md` section 9.4 |
| Acceptance tests import only `unlit.bootstrap...`; data goes into `tmp_path` | `architecture/unlit/unlit.yaml:275-290` |
| Do not edit `tests/architecture/test_rules.py`; do not loosen the profile | `AGENTS.md`, "What not to do" |

## Behaviour ported from `brd`

`brd` at `b2635ed`, `src/brd/paths.py:6-11`:

```
xdg = os.environ.get("XDG_DATA_HOME")
base = Path(xdg) if xdg else Path(os.environ["HOME"]) / ".local" / "share"
data folder = base / "brd"
```

Kept, with `unlit` as the last part: an empty `XDG_DATA_HOME` counts as unset; a set value is used as
given (relative stays relative, nothing is resolved or expanded); `HOME` is read only when `XDG_DATA_HOME`
is unset or empty; with both missing the lookup of `HOME` fails with `KeyError`.

Not kept: `brd`'s `data_dir()` creates the folder (`paths.py:10`). Here building settings and building the
app create nothing (card: out of scope).

Scenarios from `brd/tests/test_paths.py` carried over: `:6` (uses `XDG_DATA_HOME`), `:14` (defaults to
`HOME/.local/share`), `:26` (empty `XDG_DATA_HOME` is unset). Their `is_dir()` asserts become the opposite,
"nothing is created". The other tests in that file (`master_db_path`, `brd_db_path`, `project_db_path`,
`docs_dir`) are about paths `unlit` does not have or that belong to the store subtask: not ported here.

## Required outcome

### 1. `unlit/bootstrap/settings.py` (new)

- `Settings`: a frozen dataclass with one field, `data_dir: Path`. It can be built directly,
  `Settings(data_dir=...)`.
- `Settings.from_env(env: Mapping[str, str]) -> Settings`: a classmethod that takes the environment as a
  mapping and reads nothing else (not `os.environ`, not `Path.home()`). It returns
  `data_dir = Path(env["XDG_DATA_HOME"]) / "unlit"` when that key is present and non-empty, else
  `Path(env["HOME"]) / ".local" / "share" / "unlit"`. With neither, it raises `KeyError` for `"HOME"`.
  It touches no file.
- Its docstrings state the contract above, nothing more.

Passing the mapping in, instead of reading `os.environ` inside, keeps the rule testable without
`monkeypatch` and keeps the single read of the process environment in `main`. This is a deliberate departure from
the no-argument `Settings.from_env()` of `architecture.md` 9.4; do not give the parameter a default, and do not edit
that page.

### 2. `unlit/bootstrap/app.py`

- `build_app(settings: Settings) -> App`. Each call creates a new `Typer()`, registers `root.root` as its
  callback (`cli.callback()(root.root)`, the pattern `tests/cli/conftest.py:20-24` already uses), adds
  `profile_commands.app` under the name `profile`, and returns it in `App.cli`.
- `App` gains a field `settings: Settings`, the object `build_app` was given, so later subtasks find the data
  folder on the app and so the argument is not dead.
- `version` and `profile` are built as today.

### 3. `unlit/cli/root.py`

- The module-level `app = typer.Typer()` (line 3) and the `@app.callback()` decorator (line 12) go. `root` stays
  a plain function with the same parameters; its docstring `A dark software factory.` stays, since it is the help
  text. `_show_version` is unchanged.
- No other file in `unlit/` or `tests/` refers to `root.app` after this (today only `bootstrap/app.py:23` does;
  checked by grep).

### 4. `unlit/bootstrap/main.py`

- `main()` is `app = build_app(Settings.from_env(os.environ)); app.cli(obj=app)`. This is the one read of the
  process environment. Entry points `unlit` and `un` (`pyproject.toml:11-12`) are unchanged.

### 5. `tests/acceptance/conftest.py`

Builders only (`docs/project/testing.md` 8.3):

- fixture `settings(tmp_path) -> Settings`: `Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")})`. This is
  the one place acceptance tests get their settings; it goes through `from_env` so the fixture exercises the same
  path as `main`, and never sees the real `HOME`.
- fixture `client(settings)`: as today, but `build_app(settings)`.
- `tests/acceptance/test_profile.py` keeps working unchanged.

### 6. Tests

All new tests are **acceptance** tier, in `tests/acceptance/`. Reason: the acceptance tier is the only test tier
that may import `bootstrap/` (`unlit.yaml:282`), and `bootstrap/` has no test tier of its own
(`xarch where unlit/bootstrap/settings.py`: "tested by: nothing"); `xarch where tests/bootstrap/...` lies in no tier
and must not be created. A trial file `tests/acceptance/test_settings.py` importing `unlit.bootstrap.settings`
was run during speccing: `xarch check --strict` and `ruff check` both clean.

`tests/acceptance/test_settings.py`, one table over `Settings.from_env(env)`, asserting `data_dir`:

| id (sentence) | env | `data_dir` |
|---|---|---|
| the data folder is under XDG_DATA_HOME | `{"XDG_DATA_HOME": "{tmp}/xdg", "HOME": "{tmp}/home"}` | `{tmp}/xdg/unlit` |
| without XDG_DATA_HOME the data folder is under HOME | `{"HOME": "{tmp}/home"}` | `{tmp}/home/.local/share/unlit` |
| an empty XDG_DATA_HOME counts as unset | `{"XDG_DATA_HOME": "", "HOME": "{tmp}/home"}` | `{tmp}/home/.local/share/unlit` |
| a relative XDG_DATA_HOME is used as given | `{"XDG_DATA_HOME": "rel"}` | `Path("rel/unlit")` |
| XDG_DATA_HOME wins even without HOME | `{"XDG_DATA_HOME": "{tmp}/xdg"}` | `{tmp}/xdg/unlit` |

Plus, as named tests in the same file:

- **neither XDG_DATA_HOME nor HOME fails on HOME**: `Settings.from_env({})` raises `KeyError` whose `args[0]` is
  `"HOME"`.
- **building the settings and the app creates nothing**: with `env = {"XDG_DATA_HOME": str(tmp_path / "xdg")}`,
  after `build_app(Settings.from_env(env))` the folder `tmp_path / "xdg"` does not exist.
- **the app carries the settings it was built from**: `build_app(s).settings is s`.

`tests/acceptance/test_app.py`, the fresh command tree, through a command (this one meets the tier's litmus in full):

- **each build has its own command tree**: two apps built from the same `settings` fixture; `first.cli is not
  second.cli`; and `profile explain run.isolation` run on each (`CliRunner().invoke(app.cli, args, obj=app)`) exits
  0 with `ok: true` and one key named `run.isolation`.
- **the version flag answers through the built app**: `--version` exits 0 and prints the app's `version` and a
  newline.

`tests/cli/test_root.py` and `tests/cli/conftest.py` keep working unchanged: they already build their own `Typer`
from `root.root`.

Note for the reviewer: the settings table asserts a record from `bootstrap/` rather than a command's output, which
is narrower than the acceptance litmus ("run one command... assert output and exit code"). No command reads the data
folder yet, so no command can show it; there is no tier the profile offers that fits better, and the profile is not
to be changed. When the store subtask lands, a command will make the folder observable and these rows may move to
command-level scenarios.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| `XDG_DATA_HOME` and `HOME` both unset (or `XDG_DATA_HOME` empty and `HOME` unset) | `Settings.from_env` raises `KeyError('HOME')`; under `main` the program stops with that traceback, as `brd` does when it first needs its data folder. This now happens for every command, `--version` included, since the read is eager |
| `XDG_DATA_HOME` set but the folder does not exist | not an error; nothing is created or checked |
| a non-empty but odd `XDG_DATA_HOME` (relative, `~`-prefixed) | used as given; no expansion, no resolution |

No new `error.type`, no new exit code, no JSON envelope change: no command's output changes in this card.

## Out of scope

- Creating the data folder, the SQLite file, `docs/`, or any database or migration: sibling subtask (the SQLite
  client, the store's location and the first migration, design l. 175-176).
- The comment author (`--author`, `$UNLIT_AUTHOR`, `$BRD_AUTHOR`, login name; design l. 118-119): story 4.
- The clock and id ports: sibling subtask of story 1.
- `unlit.db` / `docs/` path helpers on `Settings` beyond `data_dir` (YAGNI until the store subtask).
- Any change to the `profile` commands, their output, or their rendering tests.
- CI workflow, `uv tool install`, `~/.local`, the `brd` repository and its data.

## Flagged for the maintainer

- **Eager `HOME` read.** With both `XDG_DATA_HOME` and `HOME` unset, `unlit --version` and `unlit profile ...`
  now fail, where they worked before. `brd` fails the same way, but only on commands that touch its data. Chosen:
  keep `brd`'s rule and read once at start, as the design asks (l. 116). Alternative: a lazy data folder; rejected
  as a second place that reads the environment. CI's fresh-install step runs with `HOME` set
  (`.github/workflows/ci.yml:28-32`), so it is unaffected.
- **Settings scenarios in the acceptance tier** (see the note under 6).

## For the planner

Two tasks:

1. `Settings` + `test_settings.py` with the env table and the `KeyError` test. Lands green alone: `bootstrap/` is
   untested, and the test imports only `unlit.bootstrap.settings`.
2. `build_app(settings)`, `App.settings`, the fresh tree, `root.py` without the global, `main` from `os.environ`, the
   `settings` and `client` fixtures, `test_app.py`, and the two remaining tests of `test_settings.py`: "building the
   settings and the app creates nothing" (one test, as section 6 defines it) and "the app carries the settings it was
   built from".

Run `uv run xarch where <path>` before creating each file. Table tests: `@pytest.mark.parametrize("env, expected",
[pytest.param(..., id="...")])`, csv names, list rows (`ruff.toml` flake8-pytest-style); `{tmp}` placeholders are
filled from `tmp_path` in the test body, as `tests/acceptance/test_profile.py:11-18` does. Docstrings state
contracts only; no `#` comments.

---

# 02.1.2 Bootstrap: Build the App from Settings — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `bootstrap/` reads the environment once into a frozen `Settings` (the data folder), and `build_app(settings)` builds a fresh command tree per call that carries those settings.

**Architecture:** A new `unlit/bootstrap/settings.py` holds `Settings` and a pure `Settings.from_env(env)` that reads only the mapping it is given. `build_app(settings)` creates its own `Typer()`, registers `root.root` as the callback, adds the `profile` group, and keeps `settings` on `App`. `main` is the single reader of `os.environ`. Tests are acceptance tier only, in `tests/acceptance/`, with one shared `settings` fixture built from `tmp_path`.

**Tech Stack:** Python 3.13, Typer (+ `typer.testing.CliRunner`), pytest, ruff, xarch (profile `architecture/unlit/unlit.yaml`), uv.

**Spec:** `docs/superpowers/specs/02-1-2-bootstrap-build-e7db01d6.md` (reproduced in full above this plan).

## Global Constraints

- Gates, each run alone after every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; all clean.
- The environment is never read outside `bootstrap/` and `platform/`; the one read of the process environment is in `main`.
- `Settings.from_env(env: Mapping[str, str])` reads nothing but `env` (not `os.environ`, not `Path.home()`), touches no file, and its parameter has **no default**.
- An empty `XDG_DATA_HOME` counts as unset; a set value is used as given (no expansion, no resolution); with neither key, `KeyError` for `"HOME"`.
- Building settings and building the app create nothing on disk.
- No `#` comments in `unlit/` or `tests/`. Docstrings state contracts only.
- No new runtime dependency.
- Do not edit `tests/architecture/test_rules.py`, do not loosen the profile, do not edit `docs/project/architecture.md`.
- New tests live in `tests/acceptance/` only. Never create anything under `tests/bootstrap/`.
- Table tests: `@pytest.mark.parametrize("a, b", [pytest.param(..., id="...")])` — csv names, list rows (`ruff.toml` flake8-pytest-style).
- Line length 140 (`ruff.toml`).

## Review Focus

1. **`XDG_DATA_HOME` empty and `HOME` unset** — the error-paths table says this fails like "both unset": `KeyError('HOME')`. Pinned in Task 1 (row "an empty XDG_DATA_HOME without HOME fails on HOME").
2. **A `~`-prefixed `XDG_DATA_HOME`** — must be used as given, not expanded to the user's home. Pinned in Task 1 (row "a tilde in XDG_DATA_HOME is not expanded").
3. **The real process environment leaking into `from_env`** — the test process has `HOME` set; `Settings.from_env({})` must still raise, which proves `from_env` does not fall back to `os.environ` or `Path.home()`. Pinned by the `KeyError` table in Task 1.
4. **Several apps in one process** (every acceptance test builds one) — the old code added `profile` to the module-level `root.app` again on each call. Each build must get its own tree, and each must still run `profile` commands. Pinned in Task 2 (`test_each_build_has_its_own_command_tree`).
5. **`unlit` run with neither variable set** — every command, `--version` included, now stops with `KeyError: 'HOME'`; with them set, `--version` prints the version as before. `main` has no test tier (bootstrap is untested by profile), so Task 2 has a manual check of the installed script (Step 9).

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/bootstrap/settings.py` | Create (Task 1) | `Settings` (frozen, `data_dir: Path`) and `Settings.from_env(env)` |
| `tests/acceptance/test_settings.py` | Create (Task 1), extend (Task 2) | the `from_env` table, the `KeyError` table, "creates nothing", "carries the settings" |
| `unlit/bootstrap/app.py` | Modify (Task 2) | `build_app(settings)`, fresh `Typer` per call, `App.settings` |
| `unlit/cli/root.py` | Modify (Task 2) | drop module-level `app` and its `@app.callback()`; `root` stays a plain function |
| `unlit/bootstrap/main.py` | Modify (Task 2) | `build_app(Settings.from_env(os.environ))` |
| `tests/acceptance/conftest.py` | Modify (Task 2) | `settings` fixture; `client` built from it |
| `tests/acceptance/test_app.py` | Create (Task 2) | fresh command tree; `--version` through the built app |

`xarch where` output for the new paths (already checked while planning; re-run it before creating each file):

- `unlit/bootstrap/settings.py` → part `bootstrap/`, "start the program (read its settings, build the app, run it)", may import everything, tested by nothing.
- `tests/acceptance/test_settings.py`, `tests/acceptance/test_app.py` → test, acceptance tier; may not import fakes.

---

### Task 1: `Settings` and the data-folder rule

**Files:**
- Create: `unlit/bootstrap/settings.py`
- Test: `tests/acceptance/test_settings.py` (new)

**Interfaces:**
- Consumes: nothing.
- Produces: `unlit.bootstrap.settings.Settings` — `@dataclass(frozen=True)`, one field `data_dir: Path`, constructible as `Settings(data_dir=Path(...))`; `Settings.from_env(env: Mapping[str, str]) -> Self` (classmethod).

- [ ] **Step 1: Check placement**

Run: `uv run xarch where unlit/bootstrap/settings.py && uv run xarch where tests/acceptance/test_settings.py`
Expected: the first says `part: bootstrap/`; the second says `kind: test, acceptance tier`.

- [ ] **Step 2: Write the failing test**

Create `tests/acceptance/test_settings.py`:

```python
from pathlib import Path

import pytest

from unlit.bootstrap.settings import Settings


def _filled(value: str, tmp: Path) -> str:
    return value.replace("{tmp}", str(tmp))


@pytest.mark.parametrize("env, expected", [
    pytest.param({"XDG_DATA_HOME": "{tmp}/xdg", "HOME": "{tmp}/home"}, "{tmp}/xdg/unlit",
                 id="the data folder is under XDG_DATA_HOME"),
    pytest.param({"HOME": "{tmp}/home"}, "{tmp}/home/.local/share/unlit",
                 id="without XDG_DATA_HOME the data folder is under HOME"),
    pytest.param({"XDG_DATA_HOME": "", "HOME": "{tmp}/home"}, "{tmp}/home/.local/share/unlit",
                 id="an empty XDG_DATA_HOME counts as unset"),
    pytest.param({"XDG_DATA_HOME": "rel"}, "rel/unlit",
                 id="a relative XDG_DATA_HOME is used as given"),
    pytest.param({"XDG_DATA_HOME": "~/xdg"}, "~/xdg/unlit",
                 id="a tilde in XDG_DATA_HOME is not expanded"),
    pytest.param({"XDG_DATA_HOME": "{tmp}/xdg"}, "{tmp}/xdg/unlit",
                 id="XDG_DATA_HOME wins even without HOME"),
])
def test_the_data_folder(tmp_path: Path, env, expected):
    filled = {key: _filled(value, tmp_path) for key, value in env.items()}
    assert Settings.from_env(filled).data_dir == Path(_filled(expected, tmp_path))


@pytest.mark.parametrize("env", [
    pytest.param({}, id="neither XDG_DATA_HOME nor HOME fails on HOME"),
    pytest.param({"XDG_DATA_HOME": ""}, id="an empty XDG_DATA_HOME without HOME fails on HOME"),
])
def test_without_a_data_folder_the_settings_fail_on_home(env):
    with pytest.raises(KeyError) as raised:
        Settings.from_env(env)
    assert raised.value.args[0] == "HOME"
```

Notes for the engineer: `"rel/unlit"` and `"~/xdg/unlit"` contain no `{tmp}`, so `_filled` leaves them as they are and the expected value is `Path("rel/unlit")` / `Path("~/xdg/unlit")` — that is the "used as given" check. The `KeyError` rows pass an explicit mapping while the test process itself has `HOME` set: they fail only if `from_env` reads the mapping alone.

- [ ] **Step 3: Run the test to verify it fails**

Run: `timeout 300 uv run pytest tests/acceptance/test_settings.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.bootstrap.settings'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/bootstrap/settings.py`:

```python
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Self


@dataclass(frozen=True)
class Settings:
    """What the program takes from its environment, read once at start."""

    data_dir: Path

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Self:
        """Build the settings from `env` and nothing else, touching no file.

        `data_dir` is `XDG_DATA_HOME/unlit` when `XDG_DATA_HOME` is in `env` and non-empty, used as given; otherwise
        `HOME/.local/share/unlit`. With neither, it raises `KeyError` for `"HOME"`.
        """
        xdg = env.get("XDG_DATA_HOME")
        base = Path(xdg) if xdg else Path(env["HOME"]) / ".local" / "share"
        return cls(data_dir=base / "unlit")
```

Do not give `env` a default and do not import `os` here.

- [ ] **Step 5: Run the test to verify it passes**

Run: `timeout 300 uv run pytest tests/acceptance/test_settings.py -q`
Expected: `8 passed`.

- [ ] **Step 6: Run the gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass (110 at the time of planning), `All checks passed!`, `OK: no violations` with no `strict:` findings.

- [ ] **Step 7: Commit**

```bash
git add unlit/bootstrap/settings.py tests/acceptance/test_settings.py
git commit -m "feat: bootstrap settings with the data folder read from an environment mapping"
```

---

### Task 2: `build_app(settings)` with a fresh command tree

**Files:**
- Modify: `unlit/bootstrap/app.py` (whole file, 24 lines)
- Modify: `unlit/cli/root.py:3` (delete `app = typer.Typer()`) and `unlit/cli/root.py:12` (delete `@app.callback()`)
- Modify: `unlit/bootstrap/main.py` (whole file, 6 lines)
- Modify: `tests/acceptance/conftest.py` (whole file, 13 lines)
- Modify: `tests/acceptance/test_settings.py` (add an import and two tests)
- Create: `tests/acceptance/test_app.py`
- Unchanged, must keep passing: `tests/acceptance/test_profile.py`, `tests/cli/conftest.py`, `tests/cli/test_root.py`

**Interfaces:**
- Consumes: `Settings`, `Settings.from_env(env: Mapping[str, str]) -> Settings` from Task 1; `unlit.cli.root.root` (the callback function, signature `root(ctx: typer.Context, version: bool = ...) -> None`); `unlit.cli.commands.profile.app` (a `Typer`).
- Produces: `build_app(settings: Settings) -> App`; `App` fields `cli: Typer`, `version: str`, `profile: ProfileController`, `settings: Settings`; pytest fixtures in `tests/acceptance/conftest.py`: `settings(tmp_path) -> Settings` and `client(settings)` returning `run(args: list[str]) -> click.testing.Result`.

- [ ] **Step 1: Check placement**

Run: `uv run xarch where tests/acceptance/test_app.py`
Expected: `kind: test, acceptance tier`.

- [ ] **Step 2: Write the failing tests**

Create `tests/acceptance/test_app.py`:

```python
import json

from typer.testing import CliRunner

from unlit.bootstrap.app import build_app


def _explained(app) -> tuple[int, bool, list[str]]:
    result = CliRunner().invoke(app.cli, ["profile", "explain", "run.isolation"], obj=app)
    document = json.loads(result.stdout)
    return result.exit_code, document["ok"], [key["name"] for key in document["data"]["keys"]]


def test_each_build_has_its_own_command_tree(settings):
    first, second = build_app(settings), build_app(settings)
    assert first.cli is not second.cli
    assert _explained(first) == _explained(second) == (0, True, ["run.isolation"])


def test_the_version_flag_answers_through_the_built_app(settings):
    app = build_app(settings)
    result = CliRunner().invoke(app.cli, ["--version"], obj=app)
    assert (result.exit_code, result.stdout) == (0, f"{app.version}\n")
```

In `tests/acceptance/test_settings.py`, add `from unlit.bootstrap.app import build_app` so the import block reads:

```python
from pathlib import Path

import pytest

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings
```

and append at the end of the file:

```python


def test_building_the_settings_and_the_app_creates_nothing(tmp_path: Path):
    build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "xdg")}))
    assert not (tmp_path / "xdg").exists()


def test_the_app_carries_the_settings_it_was_built_from(settings):
    assert build_app(settings).settings is settings
```

- [ ] **Step 3: Give the acceptance tests their settings**

Replace the whole of `tests/acceptance/conftest.py` with:

```python
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")})


@pytest.fixture
def client(settings: Settings):
    app = build_app(settings)

    def run(args: list[str]):
        return CliRunner().invoke(app.cli, args, obj=app)
    return run
```

This file holds builders only: no assertions go here.

- [ ] **Step 4: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest tests/acceptance -q`
Expected: FAIL — every test that builds the app (all of `test_profile.py`, `test_app.py`, the two new tests in `test_settings.py`) fails or errors with `TypeError: build_app() takes 0 positional arguments but 1 was given`; the 8 Task 1 tests still pass.

- [ ] **Step 5: Drop the module-level `Typer` from `root.py`**

Replace the whole of `unlit/cli/root.py` with:

```python
import typer


def _show_version(ctx: typer.Context, value: bool) -> None:
    if value:
        typer.echo(ctx.obj.version)
        raise typer.Exit()


def root(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", callback=_show_version, is_eager=True),
) -> None:
    """A dark software factory."""
```

The docstring stays: Typer shows it as the program's help text.

- [ ] **Step 6: Build a fresh tree in `build_app`**

Replace the whole of `unlit/bootstrap/app.py` with (note `unlit.bootstrap.settings` sorts before `unlit.cli`, or `ruff check` reports `I001`):

```python
import importlib.metadata
from dataclasses import dataclass

from typer import Typer

from unlit.bootstrap.settings import Settings
from unlit.cli import root
from unlit.cli.commands import profile as profile_commands
from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.profile.application.services.profile_service import ProfileService
from unlit.platform.files import LocalFiles


@dataclass
class App:
    cli: Typer
    version: str
    profile: ProfileController
    settings: Settings


def build_app(settings: Settings) -> App:
    profile = ProfileController(ProfileService(TomlProfileFile(LocalFiles())))
    cli = Typer()
    cli.callback()(root.root)
    cli.add_typer(profile_commands.app, name="profile")
    return App(cli=cli, version=importlib.metadata.version("unlit"), profile=profile, settings=settings)
```

- [ ] **Step 7: Read the process environment once, in `main`**

Replace the whole of `unlit/bootstrap/main.py` with:

```python
import os

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings


def main() -> None:
    app = build_app(Settings.from_env(os.environ))
    app.cli(obj=app)
```

`pyproject.toml` entry points (`unlit`, `un` → `unlit.bootstrap.main:main`) stay as they are.

- [ ] **Step 8: Run the tests to verify they pass, and that nothing still uses `root.app`**

Run: `timeout 300 uv run pytest tests/acceptance tests/cli -q`
Expected: all pass (acceptance: 12 from `test_profile.py`, 10 from `test_settings.py`, 2 from `test_app.py`).

Run: `grep -rn "root\.app" unlit tests`
Expected: no output (exit 1).

- [ ] **Step 9: Check the installed script by hand**

Run: `uv sync && .venv/bin/unlit --version && XDG_DATA_HOME=/nonexistent/x .venv/bin/un --version && test ! -e /nonexistent/x`
Expected: `0.1.0` printed twice; nothing created.

Run: `env -u HOME -u XDG_DATA_HOME .venv/bin/unlit --version 2>&1 | tail -1`
Expected: `KeyError: 'HOME'` (the flagged, accepted behaviour from the spec's error paths).

Run: `.venv/bin/unlit --help | grep -c "A dark software factory."`
Expected: `1`.

- [ ] **Step 10: Run the gates**

Run: `timeout 300 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all tests pass (114 at the time of planning), `All checks passed!`, `OK: no violations` with no `strict:` findings.

- [ ] **Step 11: Commit**

```bash
git add unlit/bootstrap/app.py unlit/bootstrap/main.py unlit/cli/root.py tests/acceptance/conftest.py tests/acceptance/test_settings.py tests/acceptance/test_app.py
git commit -m "feat: build_app(settings) builds its own command tree; main reads the environment once"
```

---

## Self-review against the spec

**Spec coverage**

| Spec item | Where |
|---|---|
| 1. `Settings` frozen, one field `data_dir`, direct construction | Task 1 Step 4; `Settings(data_dir=...)` is used directly in Task 2 (`test_the_app_carries...` goes through the fixture, `from_env` builds with `cls(data_dir=...)`) |
| 1. `from_env(env: Mapping)`, no default, reads nothing else, touches no file, `KeyError('HOME')` | Task 1 Steps 2, 4; "creates nothing" in Task 2 Step 2 |
| 1. Docstrings state the contract only | Task 1 Step 4 |
| 2. `build_app(settings) -> App`, new `Typer()` per call, `cli.callback()(root.root)`, `profile` added, `App.settings` | Task 2 Step 6 |
| 3. `root.py` without `app` and decorator; docstring kept; `_show_version` unchanged; no `root.app` users | Task 2 Steps 5, 8 (grep), 9 (help text) |
| 4. `main` = `build_app(Settings.from_env(os.environ))`; entry points unchanged | Task 2 Steps 7, 9 |
| 5. `settings` fixture through `from_env` with `tmp_path / "data"`; `client(settings)`; `test_profile.py` unchanged | Task 2 Step 3, Step 8 |
| 6. Env table (5 rows) + `KeyError` + creates nothing + carries settings | Task 1 Step 2 (5 rows plus the `~` row), Task 2 Step 2 |
| 6. `test_app.py`: own command tree via `profile explain run.isolation`; `--version` prints version and newline | Task 2 Step 2 |
| 6. `tests/cli/*` unchanged and passing | Task 2 Step 8 |
| Gates per task | Task 1 Step 6, Task 2 Step 10 |
| Error paths: both unset / empty + unset → `KeyError`; missing folder not an error; odd value used as given | Task 1 table rows, `KeyError` table; Task 2 Step 9 |
| For the planner: two tasks, split as stated | Tasks 1 and 2 |

Additions beyond the spec's table, from Review Focus: the `~` row and the "empty `XDG_DATA_HOME` without `HOME`" row; the spec's named `KeyError` test is the first row of that small table, under the same id.

**Placeholder scan:** none; every code step has its full file or full addition.

**Type consistency:** `Settings`, `Settings.from_env`, `data_dir`, `build_app(settings)`, `App.settings`, fixtures `settings` / `client` are named identically in both tasks.

**Verified while planning:** both tasks' code was applied to this worktree in a trial and reverted. Task 1 alone: 110 passed, `ruff` clean, `xarch check --strict` clean. Task 1 + Task 2: 114 passed, both checks clean; `.venv/bin/unlit --version` printed `0.1.0`; with `HOME` and `XDG_DATA_HOME` unset it ended in `KeyError: 'HOME'`.
<!-- task-pipeline: validated -->
