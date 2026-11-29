# 02.7.1 cli: `prompt` and the help epilog — spec

Card `a0c08702`, story 7 (Parity and the agent-facing text) of phase 02, first subtask. Built on `befc6ad` (stories 1-6
present). Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line).
Inventory: `docs/superpowers/specs/2026-11-28-brd-inventory.md` (cited as *inventory*, by line). Source:
`/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

Give `unlit` the two pieces of agent-facing text `brd` ships (inventory l. 120: "part of the product"):

1. **`unlit prompt`** prints a short CLAUDE.md snippet, raw: no JSON envelope, no trailing text beyond the snippet's
   own single final newline, exit 0 (`brd:src/brd/cli/project.py:11-14`, `brd:src/brd/prompt.py`).
2. **The root help carries the guide epilog**: `unlit --help` (and `unlit` with no arguments) ends with `brd`'s usage
   guide, paragraph for paragraph (`brd:src/brd/cli/_app.py:13-51`).

Both texts say `unlit` where `brd`'s say `brd` (design l. 156-157). Nothing else in them changes, except the comment
author sentence, which states `unlit`'s real order (see "Text", below).

No domain, port, adapter, controller, use case or `Result` is involved: this is static text and one command, all in
`cli/`, wired where the root is wired.

## Inherited constraints

| Constraint | Source |
|---|---|
| `prompt` prints its snippet raw; the snippet and the help epilog say `unlit` where `brd`'s say `brd` | design l. 153-157 |
| Same output, same exit codes as `brd` for the commands in scope | design l. 20-22, goal 1 l. 39 |
| Comment author default: `--author`, then `$UNLIT_AUTHOR`, then `$BRD_AUTHOR`, then the login name | design l. 118-119; `unlit/bootstrap/settings.py:6` |
| `--help` and `prompt` work without touching the store | inventory l. 118 ("`purge` and `--help`/`prompt` must work without migrating"); `brd:tests/test_single_db_migration.py:691-699` |
| A subtask is a vertical slice; `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` pass with it alone | design l. 68-71; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72; card |
| Each command: rendering tests for what is shown, acceptance tests end to end | design l. 164-167 |
| Fix the code, never the check: no baseline, no edit of `tests/architecture/test_rules.py`, no loosening of the profile | design l. 57-59; `AGENTS.md` |
| The README is story 7's, but not this card's | design l. 188-190 |

## Behaviour

### B1. `unlit prompt`

- Prints exactly the snippet below (S) to standard output, nothing to standard error, exit 0.
- The output is not JSON (parsing it fails), and it is identical whether or not a project is registered for the
  working directory, and whether or not the store exists.
- It does not create the data folder (`settings.data_dir` stays absent).
- It takes no option: `unlit prompt --pretty` is Typer's usage error, exit 2, as in `brd` (verified with `brd` at
  `b2635ed`: `No such option: --pretty`, exit 2). No test pins this message; it is Typer's.
- Help line (its docstring): `Print a short CLAUDE.md snippet explaining how to use unlit.`
- It is the **first** entry under `Commands` in `unlit --help`, as in `brd` (it is registered first in
  `brd:src/brd/cli/project.py:11`). The commands after it keep their current order.

### B2. Root help epilog

- `unlit --help` exits 0 and its output ends with the guide below (G), rendered by Typer/Rich: each paragraph one
  wrapped block, paragraphs separated by a blank line, `\[\[` in the source rendered as `[[`.
- The root description stays `unlit`'s own: `A dark software factory.` (`unlit/cli/root.py:15`). `--version` keeps
  working (`tests/cli/test_root.py`).
- Subcommand help (`unlit doc --help`, `unlit block --help`) does **not** carry the epilog, as in `brd` (the epilog is on
  the root only).

### B3. `unlit` with no arguments

- Today it exits 2 with `Missing command.` on stderr. `brd` has `no_args_is_help=True`
  (`brd:src/brd/cli/_app.py:50`): it prints the full root help (description, commands, epilog) to standard output,
  nothing to standard error, and exits **2** (verified with `brd` at `b2635ed`). `unlit` must do the same: help on
  stdout including the epilog, no `Missing command`, empty stderr, exit 2.
- It does not create the data folder.

## Text

Copy these verbatim. They are `brd`'s texts at `b2635ed` with the substitutions listed after each.

### S: the snippet (exact, ends with exactly one `\n`)

```
## Task tracking with unlit

This repo tracks work with `unlit`, a local kanban CLI. At the start of your
first session here, run `unlit --help` (and `unlit <command> --help` for any
command you use) and save what you learn to your memory. Re-run it if unlit
reports an unknown command or option.

Blocking: a card's `status` is authoritative — `blocked` already covers
blockers in other projects, not-found blockers and containers, and
`unlit next` lists only cards that can start now. `blocked_by` ids may
belong to other projects or be not-found; `blockers` gives each one's
project, title, status and `released`. Blocking a story or milestone
waits for all of its children.

**Whenever you edit a registered document, run `unlit doc update <id>` right after.**
```

Substitutions from `brd:src/brd/prompt.py`: every `brd` → `unlit` (heading, `` `brd` ``, `brd --help`,
`brd <command> --help`, "if brd reports", `brd next`, `brd doc update <id>`). The line breaks are kept as in `brd`
(including the em dash `—`), so the lines are not rewrapped even where `unlit` is longer than `brd`.

### G: the guide epilog (the block shows the string's value; in source a non-raw string opening `"""\`, as in `brd`)

Each paragraph below is one logical line in the source (written with trailing `\` continuations as in `brd`), and
paragraphs are separated by one blank line. The value ends after `options.` with no newline. The value's `\[\[` (written
`\\[\\[` in the Python source) is the Rich-markup escape that renders as `[[`.

```
Cards are units of work. There are no Epic/Story/Task types: a card with children (`--parent <its-id>`) is a container, not work, so `unlit next` skips it and surfaces its leaves.

Issues are bugs, questions, and findings that aren't work yet. An open issue can block a card (`unlit block <card> --by <issue>`); closing it, for any reason, unblocks the card.

Blocking: `status` is authoritative. `blocked` already accounts for blockers in other projects, not-found blockers, container release and a blocked parent, and `unlit next` lists only cards that can start now.

`blocked_by` is a list of ids that may belong to other projects or be not-found (the blocker's project was forgotten or not imported here); a not-found blocker blocks until its id returns. `blockers` gives each one's id, kind, project, title, status and `released`, in the same order. A card blocker releases its dependents once it is done, merged, canceled or archived; blocking a story or milestone waits for all of its children, even while its own status still reads todo.

Documents are registered `.md` files that unlit backs up. Whenever you edit a registered document, run `unlit doc update <id>` right after; after moving or renaming one, run `unlit doc update <id> --path <new>`.

Links: write \[\[doc-stem]] or \[\[<id>]] in card descriptions, issue bodies, and comments; `unlit show` lists refs and backlinks.

Comments record progress or decisions on cards and issues. The author is --author, else $UNLIT_AUTHOR, else $BRD_AUTHOR, else the OS user; agents should set UNLIT_AUTHOR to their name.

Board data lives outside the repo (~/.local/share/unlit/), keyed to the project's path. `unlit export > docs/board/snapshot.json` gives a committable snapshot; `unlit import <file>` restores it.

Output is JSON by default; add --pretty for human-readable text. Run `unlit <command> --help` for a command's options.
```

Substitutions from `brd:src/brd/cli/_app.py:13-44`: every `brd` command → `unlit`; "files that brd backs up" →
"that unlit backs up"; `~/.local/share/brd/` → `~/.local/share/unlit/` (`unlit/bootstrap/settings.py`);
`docs/board/snapshot.json` unchanged. The author sentence is **rewritten to the truth**, not just renamed:
`brd`'s "The author is --author, else $BRD_AUTHOR, else the OS user; agents should set BRD_AUTHOR to their name."
becomes the sentence above, because `unlit` reads `$UNLIT_AUTHOR` first and still honours `$BRD_AUTHOR` (design
l. 118-119; it matches `--author`'s help at `unlit/cli/commands/comments.py:30`).

Claims in G already true in `unlit` and not re-proved here: releasing statuses done/merged/canceled/archived
(`unlit/modules/board/application/logic/derived_status.py:5`); `Blocker` fields id, kind, project, title, status,
released (`unlit/modules/board/domain/published.py:26-38`); `doc update --path`; `block --by` help says
`another project` (`unlit/cli/commands/board.py:72`).

## Placement

`uv run xarch where` was run for each path:

| Path | Part | Test (tier) |
|---|---|---|
| `unlit/cli/commands/prompt.py` (new): `SNIPPET`, the `prompt` command, `register(cli)` | `cli/` (libraries: typer) | `tests/cli/commands/test_prompt.py` (rendering) |
| `unlit/cli/root.py` (edit): `GUIDE`, and `register(cli)` that installs `root` as the callback with `epilog=GUIDE, no_args_is_help=True` | `cli/` | `tests/cli/test_root.py` (rendering) |
| `unlit/bootstrap/app.py` (edit): `root.register(cli)` replaces `cli.callback()(root.root)`; `prompt_commands.register(cli)` before `projects_commands.register(cli)` | `bootstrap/` | reached by acceptance |
| `tests/cli/conftest.py` (edit): the same two lines, so rendering tests see the real wiring | test support | — |
| `tests/acceptance/test_prompt.py` (new) | acceptance (imports `bootstrap/` only) | — |

The wiring lives in `cli/root.py` rather than `bootstrap/` so that the rendering tier reaches the epilog and
`no_args_is_help` through the same `register` the program uses; `bootstrap/` has no tests of its own. The command
writes with `typer.echo(SNIPPET, nl=False)` (ruff bans `print`). `register` docstrings say what they add, as the
existing ones do (`unlit/cli/commands/snapshot.py` end of file).

## Tests

Rendering tests follow `docs/project/testing.md`: tables of `pytest.param(..., id=<outcome sentence>)`, through
`client()(args)` of `tests/cli/conftest.py`, asserting only what is shown (no exit codes); help text is compared after
stripping ANSI and collapsing whitespace and the box glyph `│`, as `tests/cli/commands/test_projects.py:133` does
(a local helper, no import from another test file). Acceptance tests use `client` and `settings` of
`tests/acceptance/conftest.py` and assert exit code, exact stdout, empty stderr and an absent data folder (pattern:
`tests/acceptance/test_projects.py:117-124`). Where help text is searched, strip ANSI and collapse whitespace first, as the
rendering tests do (Typer colours help under GitHub Actions); `stdout == S` for `prompt` is compared raw.

No unit or integration test: there is no rule, use case or adapter.

### Rendering, `tests/cli/commands/test_prompt.py` — what `prompt` shows

Rendering tier because they check what one command prints, through Typer, with no store.

| id | Asserts | Ported from |
|---|---|---|
| prompt points agents at the help and at their memory | output contains `` `unlit --help` ``, `` `unlit <command> --help` ``, `memory` | `brd:tests/test_prompt.py` `test_prompt_points_agents_at_help_and_memory` |
| prompt keeps the doc update rule inline and bold | output contains `` **Whenever you edit a registered document, run `unlit doc update <id>` right after.** `` | `test_prompt_keeps_the_doc_update_rule_inline` |
| prompt states the blocking contract | output contains each of `authoritative`, `other projects`, `not-found`, `unlit next`, `blocked_by`, `blockers`, `released`, `all of its children` | `test_prompt_states_the_blocking_contract` |
| prompt prints markdown, not JSON | output starts with `## Task tracking with unlit\n`, `json.loads` raises `JSONDecodeError`, output ends with `right after.**\n` and not `\n\n` | `brd:tests/test_cli.py:43-50` |
| prompt says unlit, never brd | the word `brd` does not occur in the output | substitution rule (design l. 156-157) |
| prompt is the first command listed in the root help | in collapsed `--help` text, `prompt Print a short CLAUDE.md snippet explaining how to use unlit.` occurs, before `init Register the current directory` | `brd` help order |

### Rendering, `tests/cli/test_root.py` — what the root help shows (added beside the version test)

Rendering tier because they check the root's help as Typer renders it.

| id | Asserts | Ported from |
|---|---|---|
| the help carries the usage guidance | collapsed `--help` contains `unlit doc update <id>`, `[[doc-stem]]`, `[[<id>]]`, `UNLIT_AUTHOR`, `container`, `unlit export`, `--pretty` | `brd:tests/test_prompt.py` `test_help_carries_the_usage_guidance` (`BRD_AUTHOR` → `UNLIT_AUTHOR`) |
| the help states the blocking contract | contains `is authoritative`, `other projects`, `not-found`, `unlit next`, `can start now`, `blocked_by`, `blockers`, `released`, `waits for all of its children` | `test_help_states_the_blocking_contract` |
| the help names every releasing status in its blocking section | the slice from `Blocking:` to `Documents are registered` contains `done`, `merged`, `canceled`, `archived`, written literally in the test (the `private-imports` guard forbids importing `_RELEASING`) | `test_help_names_every_releasing_status` |
| the help states the author order unlit reads | contains `else $UNLIT_AUTHOR, else $BRD_AUTHOR, else the OS user` and `agents should set UNLIT_AUTHOR` | author rewrite (design l. 118-119) |
| the help says the data lives under unlit's folder | contains `~/.local/share/unlit/` and not `~/.local/share/brd/` | substitution |
| the help names no brd command | the collapsed help contains none of `brd ` and `` `brd`` (the guide's only remaining `BRD` is `$BRD_AUTHOR`) | substitution rule |
| the help keeps unlit's own description | contains `A dark software factory.` | B2 |
| no arguments print the help, not a missing command error | `client()([])` output contains `A dark software factory.` and `Cards are units of work.`, and not `Missing command` | `brd:tests/test_cli.py:36-40` |
| subcommand help carries no guide | `doc --help` does not contain `Cards are units of work.` | B2 |

`brd`'s `test_block_help_says_the_blocker_may_be_in_another_project` needs no new row:
`tests/cli/commands/test_board.py:422-423` (id `block`) already asserts `it may belong to another project`.

### Acceptance, `tests/acceptance/test_prompt.py` — the program end to end

Acceptance tier because it runs the app `build_app` builds, with a real (temporary) data folder, and proves exit codes
and that no store is made.

| id | Asserts | Ported from |
|---|---|---|
| prompt prints the snippet exactly and nothing else | `client(["prompt"])`: exit 0, `stdout == S` (S written literally in the test), `stderr == ""`, `settings.data_dir.exists()` is False | `brd:tests/test_cli.py:43-50`, `brd:tests/test_single_db_migration.py:691-699` |
| prompt with an option is a usage error | `client(["prompt", "--pretty"])`: exit 2 | `brd` behaviour, B1 |
| no arguments print the help with the guide and exit 2 | `client([])`: exit 2, stdout contains `A dark software factory.` and the guide's last sentence ``Run `unlit <command> --help` for a command's options.`` (after stripping ANSI and collapsing whitespace), no `Missing command`, `stderr == ""`, data folder absent | `brd:tests/test_cli.py:36-40`, B3 |
| the doc group help creates no store | `client(["doc", "--help"])`: exit 0, `stderr == ""`, data folder absent | `brd:tests/test_single_db_migration.py:691-699` |

`--help` creating no store is already pinned by `tests/acceptance/test_projects.py:117-124`; it is not repeated. A
row with a registered project and a store present is not needed: `prompt` takes no context, so B1's "identical with
or without a project" follows from the command reading nothing; the rendering tests run with `projects=None`, which
would fail if it did.

`CliRunner` names the program after the callback (`Usage: root`), not `unlit`, so `brd`'s `Usage: brd` assertion
(`brd:tests/test_cli.py:31-34`) is not ported here; see "Out of scope".

## Not ported from `brd`

- `brd:tests/test_cli_app.py` (named by the card): it tests `Ctx`, `open_project` and the legacy migration, not the
  epilog. Project opening is covered by story 2's tests; the legacy migration is not ported (design, Calls to review
  item 2, l. 200). Nothing from it lands in this card.
- `brd:tests/test_single_db_migration.py:691-699`'s "does not migrate" clause: no legacy layout exists here; its
  remaining content (no store touched, empty stderr) is ported above.

## Out of scope

- The README's board section and the sweep of `brd`'s CLI tests against the acceptance suite: the sibling cards of
  story 7 (design l. 188-190).
- The program name in `Usage:` under `CliRunner` (`root` vs `unlit`); the installed script already shows
  `Usage: unlit`. Not changed here.
- Rewording any other help text, or the root description.
- `--pretty` on `prompt` (it has none, as in `brd`).

## Handoff to the planner

One task is enough: the command, the epilog, the wiring and their tests are one slice that passes the three gates
together (a `register` no test reaches, or an epilog no test reads, fails `xarch check --strict`). Write the plan in
the `writing-plans` format. Test-first order: rendering tests for `prompt`, then for the root help and no-args, then
the acceptance file, then the code; the gates are `uv run pytest -q`, `uv run ruff check`, `uv run xarch check
--strict`. Review Focus candidates: trailing newline of the snippet (exactly one), `\[\[` escape rendering as `[[`,
`no_args_is_help` exit code (2, not 0), the `--version` eager callback still working after the callback is re-wired,
and `tests/cli/conftest.py` mirroring `bootstrap/app.py` registration order.

---

# 02.7.1 cli: `prompt` and the help epilog Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit prompt` prints `brd`'s CLAUDE.md snippet (saying `unlit`), raw, and `unlit --help` / bare `unlit` end with `brd`'s usage guide (saying `unlit`, author order rewritten to the truth).

**Architecture:** All in `cli/`: a new `unlit/cli/commands/prompt.py` holds `SNIPPET`, the `prompt` command and `register(cli)`; `unlit/cli/root.py` gains `GUIDE` and a `register(cli)` that installs `root` as the Typer callback with `epilog=GUIDE, no_args_is_help=True`. `unlit/bootstrap/app.py` and `tests/cli/conftest.py` call the two `register`s in the same order (prompt before projects), so the rendering tier sees the real wiring. No domain, port, adapter, controller or `Result`.

**Tech Stack:** Python 3.13, Typer 0.29.3 (Rich 15 help rendering), pytest with `typer.testing.CliRunner`, ruff, xarch.

**Spec:** `docs/superpowers/specs/02-7-1-cli-prompt-and-a0c08702.md` (reproduced above this plan).

## Global Constraints

- The snippet and the help epilog say `unlit` where `brd`'s say `brd` (design l. 153-157); the only other change is the author sentence: `The author is --author, else $UNLIT_AUTHOR, else $BRD_AUTHOR, else the OS user; agents should set UNLIT_AUTHOR to their name.`
- Same output, same exit codes as `brd`: `prompt` exit 0; `prompt --pretty` exit 2; bare `unlit` prints the help to stdout, empty stderr, exit **2**.
- `--help` and `prompt` work without touching the store: `settings.data_dir` stays absent.
- No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency; no `print` (use `typer.echo`).
- Root description stays `A dark software factory.`; `--version` keeps working.
- Gates, all three, at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Fix the code, never the check: do not edit `tests/architecture/test_rules.py` or the profile.
- Do not touch the README (a sibling card's).

## Review Focus

1. **The snippet's trailing newline** — exactly one `\n` after `right after.**`, never two, and `typer.echo(..., nl=False)` so Typer adds none. Pinned by the rendering row "prompt prints markdown, not JSON" (`endswith("right after.**\n")` and not `"\n\n"`) and the acceptance row `stdout == SNIPPET`.
2. **The `\[\[` escape** — `GUIDE` must hold `\[\[` (source `\\[\\[`) so Rich renders `[[doc-stem]]`; a bare `[[` would be eaten as markup. Pinned by the root-help row "the help carries the usage guidance" (`[[doc-stem]]`, `[[<id>]]` shown).
3. **`no_args_is_help` exit code** — 2, not 0, with the help on stdout and nothing on stderr. Pinned by acceptance row "no arguments print the help with the guide and exit 2".
4. **`--version` after the re-wiring** — the eager callback must still answer once `root` is installed through `root.register(cli)`. Pinned by the existing `test_the_version_is_shown` (rendering) and `test_the_version_flag_answers_through_the_built_app` (acceptance); both run in Step 6.
5. **`tests/cli/conftest.py` mirroring `bootstrap/app.py`** — same `register` calls, same order, else the rendering tier passes against a tree the program does not build. Pinned by the rendering row "prompt is the first command listed in the root help" and the acceptance rows, which run the real `build_app`; Step 3 shows both files' wiring side by side.

---

### Task 1: `unlit prompt` and the root help guide

**Files:**
- Create: `unlit/cli/commands/prompt.py`
- Modify: `unlit/cli/root.py` (whole file, 15 lines)
- Modify: `unlit/bootstrap/app.py:6-15` (imports) and `unlit/bootstrap/app.py:89-90` (`cli = Typer()` / `cli.callback()(root.root)`)
- Modify: `tests/cli/conftest.py:6-15` (imports) and `tests/cli/conftest.py:33-36` (`cli = Typer()` / `cli.callback()(root.root)`)
- Create test: `tests/cli/commands/test_prompt.py` (rendering)
- Modify test: `tests/cli/test_root.py` (rendering; currently one test, kept)
- Create test: `tests/acceptance/test_prompt.py` (acceptance)

**Interfaces:**
- Consumes: `client` fixture of `tests/cli/conftest.py` (`client(**controllers)(args) -> click.testing.Result`, a `CliRunner().invoke` partial); `client` and `settings` fixtures of `tests/acceptance/conftest.py` (`client(args, input=None) -> Result`, `settings.data_dir: Path`).
- Produces:
  - `unlit.cli.commands.prompt.SNIPPET: str` — the snippet S, ending with exactly one `\n`.
  - `unlit.cli.commands.prompt.prompt() -> None` — the command; writes `SNIPPET` with `typer.echo(SNIPPET, nl=False)`.
  - `unlit.cli.commands.prompt.register(cli: typer.Typer) -> None` — `cli.command()(prompt)`.
  - `unlit.cli.root.GUIDE: str` — the guide G (source with `\\[\\[`, no trailing newline).
  - `unlit.cli.root.register(cli: typer.Typer) -> None` — `cli.callback(epilog=GUIDE, no_args_is_help=True)(root)`.
  - `unlit.cli.root.root` unchanged (signature and docstring).

- [ ] **Step 1: Write the failing rendering tests for `prompt`**

Create `tests/cli/commands/test_prompt.py`:

```python
import json
import re

import pytest


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


@pytest.mark.parametrize("fragments", [
    pytest.param(["`unlit --help`", "`unlit <command> --help`", "memory"],
                 id="prompt points agents at the help and at their memory"),
    pytest.param(["**Whenever you edit a registered document, run `unlit doc update <id>` right after.**"],
                 id="prompt keeps the doc update rule inline and bold"),
    pytest.param(["authoritative", "other projects", "not-found", "unlit next", "blocked_by", "blockers", "released",
                  "all of its children"],
                 id="prompt states the blocking contract"),
])
def test_prompt_shows(client, fragments):
    shown = client()(["prompt"]).output
    assert [fragment for fragment in fragments if fragment not in shown] == []


def test_prompt_prints_markdown_not_json(client):
    shown = client()(["prompt"]).output
    with pytest.raises(json.JSONDecodeError):
        json.loads(shown)
    assert (shown.startswith("## Task tracking with unlit\n"), shown.endswith("right after.**\n"), shown.endswith("\n\n")) == (
        True, True, False)


def test_prompt_says_unlit_never_brd(client):
    shown = client()(["prompt"]).output
    assert ("unlit" in shown, "brd" in shown) == (True, False)


def test_prompt_is_the_first_command_listed_in_the_root_help(client):
    shown = _plain(client()(["--help"]).output)
    first = shown.find("prompt Print a short CLAUDE.md snippet explaining how to use unlit.")
    assert (first != -1, first < shown.find("init Register the current directory")) == (True, True)
```

- [ ] **Step 2: Write the failing rendering tests for the root help**

Replace `tests/cli/test_root.py` with (the version test is kept as is, first):

```python
import re

import pytest


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def test_the_version_is_shown(client):
    assert "1.2.3" in client(version="1.2.3")(["--version"]).output


@pytest.mark.parametrize("args, present, absent", [
    pytest.param(["--help"], ["unlit doc update <id>", "[[doc-stem]]", "[[<id>]]", "UNLIT_AUTHOR", "container", "unlit export",
                              "--pretty"], [],
                 id="the help carries the usage guidance"),
    pytest.param(["--help"], ["is authoritative", "other projects", "not-found", "unlit next", "can start now", "blocked_by",
                              "blockers", "released", "waits for all of its children"], [],
                 id="the help states the blocking contract"),
    pytest.param(["--help"], ["else $UNLIT_AUTHOR, else $BRD_AUTHOR, else the OS user", "agents should set UNLIT_AUTHOR"], [],
                 id="the help states the author order unlit reads"),
    pytest.param(["--help"], ["~/.local/share/unlit/"], ["~/.local/share/brd/"],
                 id="the help says the data lives under unlit's folder"),
    pytest.param(["--help"], [], ["brd ", "`brd"],
                 id="the help names no brd command"),
    pytest.param(["--help"], ["A dark software factory."], [],
                 id="the help keeps unlit's own description"),
    pytest.param([], ["A dark software factory.", "Cards are units of work."], ["Missing command"],
                 id="no arguments print the help, not a missing command error"),
    pytest.param(["doc", "--help"], [], ["Cards are units of work."],
                 id="subcommand help carries no guide"),
])
def test_the_help_shows(client, args, present, absent):
    shown = _plain(client()(args).output)
    assert ([text for text in present if text not in shown], [text for text in absent if text in shown]) == ([], [])


def test_the_help_names_every_releasing_status_in_its_blocking_section(client):
    shown = _plain(client()(["--help"]).output)
    section = shown[shown.find("Blocking:"):shown.find("Documents are registered")]
    assert [status for status in ["done", "merged", "canceled", "archived"] if status not in section] == []
```

Note: the releasing statuses are written literally; the `private-imports` guard forbids importing `_RELEASING`.

- [ ] **Step 3: Write the failing acceptance tests**

Create `tests/acceptance/test_prompt.py` (the snippet is written literally, the em dash `—` included, one final newline):

```python
import re

SNIPPET = """## Task tracking with unlit

This repo tracks work with `unlit`, a local kanban CLI. At the start of your
first session here, run `unlit --help` (and `unlit <command> --help` for any
command you use) and save what you learn to your memory. Re-run it if unlit
reports an unknown command or option.

Blocking: a card's `status` is authoritative — `blocked` already covers
blockers in other projects, not-found blockers and containers, and
`unlit next` lists only cards that can start now. `blocked_by` ids may
belong to other projects or be not-found; `blockers` gives each one's
project, title, status and `released`. Blocking a story or milestone
waits for all of its children.

**Whenever you edit a registered document, run `unlit doc update <id>` right after.**
"""


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def test_prompt_prints_the_snippet_exactly_and_nothing_else(client, settings):
    result = client(["prompt"])
    assert (result.exit_code, result.stdout, result.stderr, settings.data_dir.exists()) == (0, SNIPPET, "", False)


def test_prompt_with_an_option_is_a_usage_error(client):
    assert client(["prompt", "--pretty"]).exit_code == 2


def test_no_arguments_print_the_help_with_the_guide_and_exit_2(client, settings):
    result = client([])
    shown = _plain(result.stdout)
    assert (result.exit_code, "A dark software factory." in shown,
            "Run `unlit <command> --help` for a command's options." in shown, "Missing command" in result.output,
            result.stderr, settings.data_dir.exists()) == (2, True, True, False, "", False)


def test_the_doc_group_help_creates_no_store(client, settings):
    result = client(["doc", "--help"])
    assert (result.exit_code, result.stderr, settings.data_dir.exists()) == (0, "", False)
```

- [ ] **Step 4: Run the new tests to verify they fail**

Run: `uv run pytest tests/cli/commands/test_prompt.py tests/cli/test_root.py tests/acceptance/test_prompt.py -q`

Expected: FAIL (14 failed, 6 passed). `prompt` is `No such command 'prompt'` (exit 2), so every test that reads `prompt`'s output or looks for it in the help fails; the root-help rows looking for the guide fail (no epilog); the no-arguments rows fail (`Missing command`). Rows that pass already and keep passing: `test_the_version_is_shown`, "the help names no brd command", "the help keeps unlit's own description", "subcommand help carries no guide", `test_the_doc_group_help_creates_no_store`, and `test_prompt_with_an_option_is_a_usage_error` (an unknown command is also exit 2; it starts proving `prompt`'s own refusal once the command exists).

- [ ] **Step 5: Implement `prompt`, the guide and the wiring**

Create `unlit/cli/commands/prompt.py`:

```python
import typer

SNIPPET = """## Task tracking with unlit

This repo tracks work with `unlit`, a local kanban CLI. At the start of your
first session here, run `unlit --help` (and `unlit <command> --help` for any
command you use) and save what you learn to your memory. Re-run it if unlit
reports an unknown command or option.

Blocking: a card's `status` is authoritative — `blocked` already covers
blockers in other projects, not-found blockers and containers, and
`unlit next` lists only cards that can start now. `blocked_by` ids may
belong to other projects or be not-found; `blockers` gives each one's
project, title, status and `released`. Blocking a story or milestone
waits for all of its children.

**Whenever you edit a registered document, run `unlit doc update <id>` right after.**
"""


def prompt() -> None:
    """Print a short CLAUDE.md snippet explaining how to use unlit."""
    typer.echo(SNIPPET, nl=False)


def register(cli: typer.Typer) -> None:
    """Add `prompt` to `cli` as a top-level command."""
    cli.command()(prompt)
```

Replace `unlit/cli/root.py` with (each paragraph one logical line through trailing `\` continuations, paragraphs separated by one blank line, `\\[\\[` in the source, no newline after `options.`):

```python
import typer

GUIDE = """\
Cards are units of work. There are no Epic/Story/Task types: a card with children \
(`--parent <its-id>`) is a container, not work, so `unlit next` skips it and surfaces its leaves.

Issues are bugs, questions, and findings that aren't work yet. An open issue can block a card \
(`unlit block <card> --by <issue>`); closing it, for any reason, unblocks the card.

Blocking: `status` is authoritative. `blocked` already accounts for blockers in other projects, \
not-found blockers, container release and a blocked parent, and `unlit next` lists only cards \
that can start now.

`blocked_by` is a list of ids that may belong to other projects or be not-found (the blocker's \
project was forgotten or not imported here); a not-found blocker blocks until its id returns. \
`blockers` gives each one's id, kind, project, title, status and `released`, in the same order. \
A card blocker releases its dependents once it is done, merged, canceled or archived; blocking \
a story or milestone waits for all of its children, even while its own status still reads todo.

Documents are registered `.md` files that unlit backs up. Whenever you edit a registered document, \
run `unlit doc update <id>` right after; after moving or renaming one, run \
`unlit doc update <id> --path <new>`.

Links: write \\[\\[doc-stem]] or \\[\\[<id>]] in card descriptions, issue bodies, and comments; \
`unlit show` lists refs and backlinks.

Comments record progress or decisions on cards and issues. The author is --author, else \
$UNLIT_AUTHOR, else $BRD_AUTHOR, else the OS user; agents should set UNLIT_AUTHOR to their name.

Board data lives outside the repo (~/.local/share/unlit/), keyed to the project's path. \
`unlit export > docs/board/snapshot.json` gives a committable snapshot; `unlit import <file>` restores it.

Output is JSON by default; add --pretty for human-readable text. \
Run `unlit <command> --help` for a command's options."""


def _show_version(ctx: typer.Context, value: bool) -> None:
    if value:
        typer.echo(ctx.obj.version)
        raise typer.Exit()


def root(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", callback=_show_version, is_eager=True),
) -> None:
    """A dark software factory."""


def register(cli: typer.Typer) -> None:
    """Install `root` as `cli`'s callback, the usage guide as the root help's epilog, and the root help as the answer to no
    command."""
    cli.callback(epilog=GUIDE, no_args_is_help=True)(root)
```

In `unlit/bootstrap/app.py`, add the import in sorted position (after `from unlit.cli.commands import projects as projects_commands`; `projects` sorts before `prompt`):

```python
from unlit.cli.commands import prompt as prompt_commands
```

and replace

```python
    cli = Typer()
    cli.callback()(root.root)
    cli.add_typer(profile_commands.app, name="profile")
    projects_commands.register(cli)
```

with

```python
    cli = Typer()
    root.register(cli)
    cli.add_typer(profile_commands.app, name="profile")
    prompt_commands.register(cli)
    projects_commands.register(cli)
```

In `tests/cli/conftest.py`, add the same import in the same sorted position (after `from unlit.cli.commands import projects as projects_commands`):

```python
from unlit.cli.commands import prompt as prompt_commands
```

and replace

```python
        cli = Typer()
        cli.callback()(root.root)
        cli.add_typer(profile_commands.app, name="profile")
        projects_commands.register(cli)
```

with

```python
        cli = Typer()
        root.register(cli)
        cli.add_typer(profile_commands.app, name="profile")
        prompt_commands.register(cli)
        projects_commands.register(cli)
```

The rest of both files is unchanged; after the edit the two command trees are registered by identical lines in identical order (Typer lists top-level commands before groups, so `prompt` shows first under `Commands` though `profile` is added before it).

- [ ] **Step 6: Run the new tests and the neighbours they could break**

Run: `uv run pytest tests/cli/commands/test_prompt.py tests/cli/test_root.py tests/acceptance/test_prompt.py tests/acceptance/test_app.py tests/acceptance/test_projects.py -q`

Expected: PASS, all of them (`test_app.py` and `test_projects.py` hold the `--version` and `--help`-creates-no-store tests that the re-wired callback must keep green).

If "the help carries the usage guidance" fails on `[[doc-stem]]`, the source has a bare `[[` instead of `\\[\\[`: Rich read it as markup. (One backslash, `\[\[`, yields the same string and passes the tests, but is an invalid escape sequence that raises `SyntaxWarning`; write two.) If the snippet row fails on `\n\n`, `nl=False` is missing.

- [ ] **Step 7: Run the three gates**

Run: `uv run pytest -q`
Expected: all tests pass, none skipped or xfailed by this change.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: `OK: no violations` (no `strict:` findings: `prompt.py` is reached by `tests/cli/commands/test_prompt.py`, `root.register` by every rendering test through the conftest).

- [ ] **Step 8: Commit**

```bash
git add unlit/cli/commands/prompt.py unlit/cli/root.py unlit/bootstrap/app.py tests/cli/conftest.py \
        tests/cli/commands/test_prompt.py tests/cli/test_root.py tests/acceptance/test_prompt.py
git commit -m "feat: unlit prompt printing brd's CLAUDE.md snippet, the root help ending with the usage guide, bare unlit showing it"
```

---

## Self-review

- **Spec coverage.** B1 (snippet exact, stdout only, exit 0, not JSON, no data folder, `--pretty` exit 2, help line, first command): Steps 1, 3, 5. B2 (epilog on root, rendered `[[`, description and `--version` kept, no epilog on subcommands): Steps 2, 5, 6. B3 (no args: help on stdout with epilog, no `Missing command`, empty stderr, exit 2, no data folder): Steps 2, 3. Text S and G verbatim with the substitutions and the author rewrite: Step 5 (code) and Step 3 (S literal in the test). Placement table: every path in Files. Every rendering and acceptance row of the spec is a test id or test name above. The README and `Usage: root` are out of scope and untouched.
- **Placeholders.** None: every code step shows the full code or the exact lines replaced.
- **Type consistency.** `SNIPPET`, `prompt`, `register` in `unlit/cli/commands/prompt.py`; `GUIDE`, `root`, `register` in `unlit/cli/root.py`; called as `prompt_commands.register(cli)` and `root.register(cli)` in both `bootstrap/app.py` and `tests/cli/conftest.py`.
- **Review Focus.** Each of the five lines names the test that pins it; all are in Task 1.
<!-- task-pipeline: validated -->
