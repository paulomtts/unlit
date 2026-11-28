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
