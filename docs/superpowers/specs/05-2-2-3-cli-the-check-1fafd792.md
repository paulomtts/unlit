# 05.2.2.3 cli: the check command

Card `1fafd792`, the third and last subtask of story S2 ("The check command", `963c6291`) of milestone M05.2 ("card
rules"), blocked by 05.2.2.2 (`d76d9322`, the check use case). The parent design is
`docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md`, cited below as "design l. N"; the milestone plan is
`docs/superpowers/plans/2026-12-08-phase-05-card-rules.md`, cited as "plan l. N".

This card puts `unlit check` on the command line: a Typer command that sends `CheckShape` to
`RunsController.check` and prints its answer in the engine's envelope, registered in the app and in the CLI tests'
client, with the replay's root-help pin and the deviations' help section brought in line. Everything below the command
(the service, the command object, the two result variants, the controller method and its wiring) is already on the
branch from cards 05.2.2.1 and 05.2.2.2 and is not changed.

## 0. Where the card, the design and the code disagree

- **The tier of `tests/cli/commands/test_check.py`.** Design l. 236 calls it `unit`; the profile
  (`uv run xarch where tests/cli/commands/test_check.py`) gives it the **rendering** tier: a fake controller injected,
  asserting what is shown. The code wins: it is a rendering test, in the shape of `tests/cli/commands/test_reset.py`.
- **Exit codes in a rendering test.** The rendering tier's litmus says "never an exit code"; design l. 236 asks the
  test to cover "exit 0 and 3", and the existing `test_reset_renders_the_controllers_answer`
  (`tests/cli/commands/test_reset.py:48-51`) asserts `result.exit_code` beside the printed text. The exit code is part
  of what the terminal shows for one `Result` (`engine_fail` exits 3, `unlit/cli/terminal.py:78`), so this card follows
  `test_reset` and the design. `xarch check --strict` passes `test_reset` today; it must pass `test_check` too.
- Nothing else disagrees. The card body, design sections 4.1 and 4.5 (l. 125-138, l. 204-213) and the code agree on
  the command, its help line, its exit codes and the files it touches.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| Usage `unlit check [MILESTONE] [--repo-dir PATH] [--pretty]` | design l. 127-129 |
| `MILESTONE` optional, a milestone id or title substring; omitted means every open milestone | design l. 131-132 |
| `--repo-dir` the repository and board to check, default `.` | design l. 133 |
| `--pretty` indents the JSON envelope | design l. 134 |
| Help line exactly `Check that the board has the shape a run accepts, and plan nothing.` | design l. 135; card |
| An engine command: compact JSON with sorted keys, exit 0 for a pass, exit 3 for a refusal | design l. 137-138 |
| The passed answer `{"data":{"milestones":[...]},"ok":true}`, `[]` when no milestone is open | design l. 165-171 |
| A refusal `{"ok": false, "error": {"type", "message"}}`, exit 3; for one milestone exactly the dry run's `CardShapeError` text, for several each misshapen milestone's text in judged order joined by a newline | design l. 173-181 |
| The command lives in `unlit/cli/commands/check.py` and is registered in `unlit/bootstrap/app.py` right after `reset` | design l. 197; plan l. 114-115 |
| The `client` fixture of `tests/cli/conftest.py` registers it as it registers `reset` | plan l. 116; card |
| The root help gains one row; no other row moves; `run --help` does not change | design l. 206-212 |
| `tests/scenario/replay_help.py` `HELP_TEXTS[('--help',)]` gains the `check` row; no other key, no other file under `tests/scenario/`, no recording | design l. 209-211, l. 224-225; plan l. 117-118; design l. 322 (open question 9) |
| `docs/project/engine-deviations.md`, only the section "Help and usage text is `unlit`'s own", says the root help lists `check`, a command `am` does not have | design l. 210-213; plan l. 119-120 |
| Not a deviation of behaviour: `am` has no such command | design l. 213 |
| Envelope, exit codes 0/1/3, events frozen; no new error type, exit code, event or flag | design l. 217-218; card |
| `check` and its refusal write nothing under the data folder | design l. 219-220 |
| Tests written first, each failing for the right reason before its code; no private name reached; nothing skipped or xfail; no wall-clock assertion | design l. 241; `CLAUDE.md`; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only | `CLAUDE.md` |
| Placement by the profile; `uv run xarch where <path>` before any new file | design l. 188-190; `AGENTS.md` |
| Gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; and the scenario selection of section 6 run and reported | `CLAUDE.md`; plan l. 133-134; card |

## 2. Scope

In scope, and nothing else:

1. `unlit/cli/commands/check.py` (new): the function `check` and `register(cli)`.
2. `unlit/bootstrap/app.py`: the import `from unlit.cli.commands import check as check_commands` in the sorted block of
   `unlit.cli.commands` imports (between `cancel` and `comments`), and `check_commands.register(cli)` on the line after
   `reset_commands.register(cli)` (today `unlit/bootstrap/app.py:742`).
3. `tests/cli/conftest.py`: the same import in its sorted block, and `check_commands.register(cli)` after
   `reset_commands.register(cli)` (today `tests/cli/conftest.py:76`).
4. `tests/cli/commands/test_check.py` (new): section 5.1.
5. `tests/acceptance/test_check.py` (new): section 5.2.
6. `tests/acceptance/test_composition.py`: one new test, section 5.3. The existing
   `test_the_app_holds_the_workflow_and_runs_controllers_and_registers_the_engine_commands` stays as it is.
7. `tests/scenario/replay_help.py`: one row in `HELP_TEXTS[('--help',)]`, section 4.1.
8. `docs/project/engine-deviations.md`: the section `## Help and usage text is `unlit`'s own` only, section 4.2.

Out of scope:

- `ShapeCheckService`, `CheckShape`, `ShapeChecked`, `CheckRefused`, `CheckResult`, `RunsController.check` and their
  wiring and tests (cards 05.2.2.1 and 05.2.2.2): read, never changed.
- The card run's refusal and its tests, including `tests/acceptance/test_engine_commands.py` (card 05.2.1.1, story S1).
  That file is read for its shape and never edited or imported from.
- `README.md`, `unlit prompt` and the usage guide, `run --help` (card 05.2.3.1; design l. 212, l. 268, l. 307).
- Any recording under `tests/scenario/recordings/`, any other file or key under `tests/scenario/`.
- Any other section of `docs/project/engine-deviations.md`, the engine test map, `docs/roadmap.html`.
- Everything of design section 9 (l. 301-308): a `--story` or `--card` form of `check`, a structured list of problems,
  warnings, a check at `add` or `block` time, the `setup-milestone` skill.

## 3. Behaviour

### 3.1 The command

`unlit check [MILESTONE] [--repo-dir PATH] [--pretty]`, a top-level command named `check`.

- `MILESTONE`: an optional positional argument shown as `MILESTONE`, default `None`. Its help text names what it is: a
  milestone card id or title substring, every open milestone when omitted. The value is passed through **unchanged**:
  `None` when omitted, and any typed string as it is, the empty string included (the service treats `""` as a name,
  `shape_check_service.py`, docstring of `check`).
- `--repo-dir PATH`: default `Path(".")`, passed as typed (not resolved). Its help names it as the repository whose
  board is checked.
- `--pretty`: a flag, default off; help `Indent the JSON envelope.` (as every engine command says it).
- The function's docstring is exactly the one line `Check that the board has the shape a run accepts, and plan
  nothing.`, so that is both the root help's row and the first line of `unlit check --help`.

The command sends exactly one `CheckShape(repo_dir, milestone)` to `runs_controller(ctx).check(...)` and renders:

| Controller answer | Printed (stdout) | Exit |
|---|---|---|
| `ShapeChecked(data)` | `engine_show(data, pretty=pretty)`: `{"data":<data>,"ok":true}` compact with sorted keys, or indented by 2 with `--pretty` | 0 |
| `CheckRefused(kind, message)` | `engine_fail(kind, message, pretty=pretty)`: `{"error":{"message":<message>,"type":<kind>},"ok":false}`, likewise | 3 |

A missing or malformed option (an unknown flag, `--repo-dir` without a value) is Typer's usage error, exit 2, and the
controller is not called; this is Typer's behaviour, not new code.

`register(cli: typer.Typer) -> None` adds `check` as a top-level command, with a docstring in the style of `reset`'s
(`Add `check` to `cli` as a top-level command.`).

The command reads no setting, touches no file and calls nothing but `runs_controller(ctx).check`. Imports allowed by
the profile for `cli/`: `typer`, `unlit.cli.dependencies`, `unlit.cli.terminal`, `unlit.modules.runs.contract`.

### 3.2 Through the real app

Built by `bootstrap/` on a real board in a temporary data folder:

- `check <milestone>` of a milestone whose one story holds subtasks with no `blocked_by` edge between them prints
  **the same envelope** (`ok`, `error.type` = `CardShapeError`, `error.message`) as `run --milestone <milestone>
  --branch-prefix m5 --base-branch main --dry-run` prints for that board, exits 3, and leaves the data folder exactly
  as it was (no `runs.db`, every other file byte for byte the same).
- The same board with its subtasks chained (each blocked by the one before) passes: exit 0, `{"data":{"milestones":
  [{"milestone_id": <id>, "title": <title>}]},"ok":true}`.
- `check` with no name over a board with several open milestones, of which two are misshapen, one is well shaped and
  one finished milestone is misshapen: exit 3, `CardShapeError`, the message is the two open misshapen milestones'
  own texts (each equal to that milestone's named `check` message) in judged order, joined by `\n`; the finished one
  and the well-shaped one are not named.
- `check` with no name over a board with no open milestone passes with `{"data":{"milestones":[]},"ok":true}`, exit 0:
  for an empty board, and for a board whose only milestone is misshapen but finished.

### 3.3 The root help

`unlit --help` lists `check` on one row, right after `reset`'s and before `events`', with the help line above. Under
the drive's terminal pins (`COLUMNS=100 NO_COLOR=1 TERM=dumb PYTHONIOENCODING=utf-8`, `tests/scenario/drive.py`
`TERMINAL_PINS`) the row is, 100 characters wide:

```
│ check     Check that the board has the shape a run accepts, and plan nothing.                    │
```

No other row of the root help changes (design l. 206-208): `check` is shorter than `projects` and the line fits.

## 4. Docs and the replay pin

### 4.1 `tests/scenario/replay_help.py`

In `HELP_TEXTS[('--help',)]`, one string inserted after the `reset` row (today line 55) and before the `events` row:
the row of 3.3 exactly as `unlit --help` prints it under `TERMINAL_PINS`. The engineer takes it from the real output
(`env COLUMNS=100 NO_COLOR=1 TERM=dumb PYTHONIOENCODING=utf-8 uv run unlit --help`) and compares it with 3.3; if they
differ, the real output wins and the report says so. No other key and no other line of the file changes.

### 4.2 `docs/project/engine-deviations.md`

Only the section `## Help and usage text is `unlit`'s own` (today l. 1001-1023). Its **`unlit`.** bullet gains one
clause, in the file's style: the root help also lists `check` (`Check that the board has the shape a run accepts, and
plan nothing.`), a command `am` does not have. Its **Commit.** bullet may name milestone M05.2 for that row. Nothing
else in the file changes; the behaviour itself is not a deviation (design l. 213), so no new section is added.

## 5. Tests

Every test is written before the code it pins and run red first for the right reason (the command not registered:
Typer's "No such command 'check'", exit 2; the row missing from the help).

### 5.1 `tests/cli/commands/test_check.py`, rendering tier

Why this tier: the profile gives `tests/cli/commands/` the rendering tier; the tests inject a `Mock` controller
through the `client` fixture and assert only what the terminal shows for one `Result` (stdout and exit code), plus the
command object sent, as `test_reset.py` does.

- `test_check_renders_the_controllers_answer`, parametrized over `(answer, args, code, printed, sent)`, asserting
  `(result.exit_code, result.stdout, runs.check.call_args.args) == (code, printed, (sent,))` with
  `runs = Mock(check=Mock(side_effect=answer))`. Rows:
  - `passed`: `["check"]` → 0, `{"data":{"milestones":[{"milestone_id":"m1","title":"Milestone 5"}]},"ok":true}\n`,
    `CheckShape(Path("."), None)`;
  - `with-a-milestone`: `["check", "Milestone 5"]` → 0, same line, `CheckShape(Path("."), "Milestone 5")`;
  - `with-an-empty-name`: `["check", ""]` → 0, same line, `CheckShape(Path("."), "")` (the name passes unchanged);
  - `with-repo-dir`: `["check", "--repo-dir", "rel/dir"]` → 0, same line, `CheckShape(Path("rel/dir"), None)`;
  - `pretty`: `["check", "--pretty"]` → 0, the same data indented by 2, `CheckShape(Path("."), None)`;
  - `refused`: `["check"]` with the answer `CheckRefused("CardShapeError", "card shape: two\nlines")` → 3,
    `{"error":{"message":"card shape: two\nlines","type":"CardShapeError"},"ok":false}\n` (the newline escaped as
    JSON escapes it);
  - `refused-pretty`: the same refusal with `--pretty` → 3, indented by 2.
- `test_check_with_an_unknown_option_is_a_usage_error`: `["check", "--card", "c1"]` → exit 2, controller not called.
- `test_check_help_names_its_argument_and_options`: `check --help`, flattened with a local `_plain` as in
  `test_reset.py`, holds the help line, the argument's and both options' help texts, and `MILESTONE`, `--repo-dir`,
  `--pretty`.

### 5.2 `tests/acceptance/test_check.py`, acceptance tier (new file, its own fixtures)

Why this tier: it builds the app with `bootstrap/` on a temporary data folder and a real git repository, runs one
command with its arguments and asserts the parsed envelope and the exit code. It defines its own `git`, `repo`, `app`,
`invoke` and `tree` helpers in the shape of `tests/acceptance/test_engine_commands.py:42-127` and its own board
builders (`init`, `add --title ... --parent ...`, `block <dependent> --by <blocker>`, `update <id> --status done`),
importing nothing from that file. It may use nothing of `tests/acceptance/conftest.py`.

- `test_a_check_of_an_unchained_milestone_prints_the_dry_runs_refusal_and_creates_nothing`: a milestone, its story and
  four subtasks with no edge. The data folder snapshot is taken after the board is built; `check <milestone title>
  --repo-dir <repo>` gives exit 3 and an envelope equal to the one `run --milestone <title> --branch-prefix m5
  --base-branch main --dry-run --repo-dir <repo>` gives (type `CardShapeError`); `runs.db` does not exist and the
  snapshot is unchanged after `check`.
- `test_a_check_of_a_chained_milestone_passes`: the same board, chained → exit 0, `{"data": {"milestones":
  [{"milestone_id": <milestone id>, "title": <title>}]}, "ok": true}`.
- `test_a_check_with_no_name_names_every_misshapen_open_milestone`: four milestones, each with one story and two
  subtasks: `First` unchained, `Second` unchained and blocked by `First` (so judged order is fixed), `Chained` chained,
  `Finished` unchained with its root updated to `done`. `check --repo-dir <repo>` → exit 3, type `CardShapeError`,
  message equal to `"\n".join([<check First message>, <check Second message>])`, each taken from a named `check` of
  that milestone; neither `Chained`'s nor `Finished`'s id is in the message.
- `test_a_check_of_a_board_with_no_open_milestone_passes`, parametrized `empty board` (only `init`) and `a finished
  misshapen milestone` (an unchained milestone whose root is updated to `done`): exit 0,
  `{"data": {"milestones": []}, "ok": true}`.

### 5.3 `tests/acceptance/test_composition.py`, acceptance tier

- `test_the_root_help_lists_check`: `an_app(tmp_path)`, `--help` → exit 0 and some line of stdout, with the ANSI
  escapes removed first (`re.sub(r"\x1b\[[0-9;]*m", "", ...)`: Typer forces colour when `GITHUB_ACTIONS` or
  `FORCE_COLOR` is set, so CI's output holds them) and then the box character `│` and surrounding spaces stripped,
  starts with `check ` and contains `Check that the board has the
  shape a run accepts`. (A bare `" check " in stdout` could match prose, so the row is asserted.) Why acceptance: it
  builds the app with `bootstrap/` and reads one command's output.

### 5.4 Scenario selection, outside the gates

The three gates do not collect `tests/scenario/`. The engineer runs

```
uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py tests/scenario/test_help_of_checked_only.py -q -k "contract_am or help or expectation"
```

before and after the pin edit: before, the `contract_am` help comparison fails on the missing row (that is the pin
working); after, it is green. The report says that it ran and quotes its last line.

## 6. Errors and edge cases the command must survive

| Input | Behaviour |
|---|---|
| `check ""` | `CheckShape(Path("."), "")` sent; the service's answer rendered (an empty name is a name) |
| A refusal message with newlines (several milestones) | printed as one JSON line with `\n` escaped; `--pretty` indents keys, not the message |
| `--repo-dir` a folder that is no repository | the controller's `CheckRefused(<store kind>, ...)`, exit 3, as rendered by `engine_fail` |
| An unknown option, e.g. `--card` or `--story` | Typer usage error, exit 2, the controller not called |
| `check` called twice on the same board | the same answer; nothing written either time |

## 7. Done when

- The files of section 2 changed as described and no other.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` green.
- The scenario selection of 5.4 green, its output reported.
- No existing test turned red; the report names every test added and states that none was changed.
