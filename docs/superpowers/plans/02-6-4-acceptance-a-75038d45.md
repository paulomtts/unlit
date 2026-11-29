# 02.6.4 acceptance: a board exported by `brd` imports without loss — spec

Card `75038d45`, story 6 (Export and import) of phase 02, fourth and last subtask. Built on 02.6.1 (`export`), 02.6.2
and 02.6.3 (`import`, every accepted shape, placement by record), all present at `68aa227`. Parent design:
`docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as *design*, by line). Previous spec:
`docs/superpowers/specs/02-6-3-board-import-74a1bded.md` (cited as *02.6.3*, by line); it deferred this fixture here
(02.6.3 l. 23, l. 516). Source: `/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`).

## Intent

Prove the roadmap's "an existing `brd` database imports without loss" (design l. 15-18, goal 3 at l. 41-42) with
`brd`'s own output, not with snapshots `unlit` wrote or a test built by hand:

1. A snapshot written by the real `brd export --all`, from a small board that uses every entity kind, is committed as
   a fixture under `tests/acceptance/fixtures/`.
2. `unlit import` of that snapshot into an empty store succeeds, and `unlit export --all` of the result **equals the
   fixture**: byte for byte on standard output, once the two recorded project roots are substituted.
3. Because link references are not in a snapshot (only explicit ones are, design l. 97), a second fixture holds
   `brd show` of every entity on the same board; `unlit show` of each, after the import, equals it byte for byte.
   This proves the link references were rebuilt, the derived statuses re-derived, and the not-found edge kept.

This subtask adds **tests and fixtures only**. A trial run while writing this spec (board below, generated with `brd`
at `b2635ed`, imported with `unlit` at `68aa227`) gave byte-equal `export --all` output and byte-equal `show` for all
ten entities, and an import report with `not_found_edges: 1`. No change under `unlit/` is expected. If the fresh
fixture shows a difference, the code is fixed, never the fixture or the check (card; `AGENTS.md`).

## Inherited constraints

| Constraint | Source |
|---|---|
| `unlit import` reads what `brd export --all` writes, ids, timestamps, comments, tags, references and document backups intact | design l. 41-42; card |
| "The same output": same envelope, field names, `error.type`, exit codes, `--pretty` text | design l. 20-22 |
| Ids and timestamps are compared by shape **run to run**; here they come from one file and must match exactly | design l. 21-22 (the import keeps them, 02.6.3 l. 9-25) |
| Import accepts a full `{"ok": ..., "data": ...}` envelope, so `brd`'s raw stdout is a valid input | design l. 99; 02.6.3 l. 21, step 2.1 |
| A multi-project snapshot is placed by record; every recorded root must be an existing absolute folder; the working directory is ignored | 02.6.3 l. 17-19 |
| `blocked` is derived, never stored; a `todo` card reads `blocked` when a blocker is not found or is an open issue | design l. 126-131 |
| Edges to something forgotten read not-found and reconnect if the id returns; `show` is global | design l. 138-141 |
| Link references are rebuilt from an entity's text and its comments | design l. 147-149 |
| Do not touch the `brd` repository or `brd`'s data | design l. 53; card |
| Tests in the tier their folder gives them; acceptance tests build the app with `bootstrap/` and assert parsed output and exit code | design l. 63-66, 159-167; `docs/project/testing.md` §3.4 |
| Three gates green with this subtask alone; no baseline, no edit of `tests/architecture/test_rules.py`, no loosening of the profile | design l. 57-59, 67-71; card; `AGENTS.md` |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 63-66, 72-73; card |
| `uv run xarch where <path>` before each new file | card; `AGENTS.md` |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

### One conflict, and how it is resolved

`docs/project/testing.md` §7 (l. 266) says acceptance data is "files written into `tmp_path` by the test; never the
repository's own files". The card requires a committed fixture. **The card wins**, reconciled this way: the test reads
the committed fixture as text, substitutes the roots, **writes the result into `tmp_path`**, and imports that file.
The command never reads a repository file, and nothing in the repository is written. No guard in `testing.md` §9
forbids this; `xarch where tests/acceptance/fixtures/brd_export_all.json` reports "support, acceptance tier".

## The board

Built with the real `brd` CLI (option names checked in `brd:src/brd/cli/cards.py:11-210`,
`brd:src/brd/cli/issues.py:11-80`, `brd:src/brd/cli/comments.py:13-30`, `brd:src/brd/cli/docs.py:13-35`,
`brd:src/brd/cli/refs.py:10-24`, `brd:src/brd/cli/project.py:17-90`). Three projects are registered in this order:
`gamma`, `beta`, `alpha` (so the export lists `beta` before `alpha`: projects export by `created_at`).

| Entity | Project | What it covers |
|---|---|---|
| `Gamma card` | gamma | a blocker whose project is later forgotten |
| `Beta root` (card) | beta | a parentless card, description null, blocker in another project of `Story` |
| `Beta child` (card, `done`) | beta | a child, description set, a stored non-default status; target of an explicit cross-project ref |
| `Epic` (card) | alpha | three-level nesting root; blocked by a **closed** issue (released, so it reads `todo`) |
| `Story` (card, child of `Epic`) | alpha | blocked by `Beta root` (cross-project) and the open issue: exports **`blocked`**, stored `todo`; description links `[[<Beta root id>]]` and `[[notes]]` |
| `Task` (card, child of `Story`, `in_progress`) | alpha | the third level; source of an explicit ref to `Beta child` |
| `Done step` (card, child of `Epic`, `done`) | alpha | a released sibling |
| `Waiting` (card) | alpha | blocked by `Gamma card` after `gamma` is forgotten: a dangling edge, reads `blocked`, report counts it in `not_found_edges` |
| `Open bug` (issue, open) | alpha | blocks `Story`; body links `[[<Task id>]]`; carries a comment |
| `Closed bug` (issue, closed `wontfix`) | alpha | an explicit ref (`--ref`) to `Done step`; blocks `Epic` |
| `Notes` (document `notes.md`, tags `design`, `plan`) | alpha | a tagged document whose content links `[[<Epic id>]]`; target of an explicit ref from `Epic` |
| two comments, author `tester` | alpha | one on `Story` (`waiting on [[notes]]`, a stem link inside a comment), one on `Open bug` (`repro steps near [[<Done step id>]]`, the only place that link is written, so `Open bug`→`Done step` exists only if comments are reindexed) |

### How the fixtures are generated

Run once by the engineer, outside the repository, with `brd`'s source at `b2635ed` (never the installed `brd`, never
`uv run` inside the `brd` repository, never the real `XDG_DATA_HOME`). The script lives in a scratch folder, is not
committed, and its output is copied into the repository by the last two commands. It needs the worktree's `.venv`
synced (`uv sync`), whose `typer` `brd` imports.

```bash
#!/usr/bin/env bash
set -euo pipefail
REPO="$(git rev-parse --show-toplevel)"
W="$(mktemp -d)"; mkdir -p "$W/xdg" "$W/alpha" "$W/beta" "$W/gamma"
PY="$REPO/.venv/bin/python"
brd() { PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/home/mtts/Code/brd/src XDG_DATA_HOME="$W/xdg" "$PY" -c 'from brd.cli import app; app()' "$@"; }
id() { "$PY" -c 'import json,sys; print(json.load(sys.stdin)["data"]["id"])'; }
cd "$W/gamma"; brd init --name gamma >/dev/null
G=$(brd add --title "Gamma card" | id)
cd "$W/beta"; brd init --name beta >/dev/null
B1=$(brd add --title "Beta root" | id)
B2=$(brd add --title "Beta child" --description "under beta root" --parent "$B1" | id)
brd update "$B2" --status done >/dev/null
cd "$W/alpha"; brd init --name alpha >/dev/null
E=$(brd add --title "Epic" | id)
S=$(brd add --title "Story" --description "see [[$B1]] and [[notes]]" --parent "$E" --blocked-by "$B1" | id)
T=$(brd add --title "Task" --parent "$S" | id)
brd update "$T" --status in_progress >/dev/null
D=$(brd add --title "Done step" --parent "$E" | id)
brd update "$D" --status done >/dev/null
I1=$(brd issue open --title "Open bug" --body "breaks [[$T]]" --blocks "$S" | id)
I2=$(brd issue open --title "Closed bug" --ref "$D" | id)
brd issue close "$I2" --reason wontfix >/dev/null
brd comment add "$S" "waiting on [[notes]]" --author tester >/dev/null
brd comment add "$I1" "repro steps near [[$D]]" --author tester >/dev/null
printf '# Notes\n\nPlan for [[%s]].\n' "$E" > "$W/alpha/notes.md"
N=$(brd doc add notes.md --title "Notes" --tag design --tag plan | id)
brd ref add "$E" "$N" >/dev/null
brd ref add "$T" "$B2" >/dev/null
brd block "$E" --by "$I2" >/dev/null
WT=$(brd add --title "Waiting" --blocked-by "$G" | id)
brd forget "$W/gamma" >/dev/null
brd export --all > "$W/export.json"
rm "$W/alpha/notes.md"
for x in "$B1" "$B2" "$E" "$S" "$T" "$D" "$WT" "$I1" "$I2" "$N"; do brd show "$x" >> "$W/show.jsonl"; done
mkdir -p "$REPO/tests/acceptance/fixtures"
sed -e "s#\"$W/alpha\"#\"@ALPHA_ROOT@\"#; s#\"$W/beta\"#\"@BETA_ROOT@\"#" "$W/export.json" > "$REPO/tests/acceptance/fixtures/brd_export_all.json"
cp "$W/show.jsonl" "$REPO/tests/acceptance/fixtures/brd_show.jsonl"
```

Why each choice:

- `notes.md` is deleted **after** the export and **before** the `show` captures, so `brd show` of the document reads
  `source_state: "missing"`, the state `unlit` will report with an empty project root. The export itself was taken
  with the file present (`ok`), which is the normal case a user exports from.
- `--author tester` keeps the OS login out of the fixture; the roots are replaced by placeholders, so no home path or
  temporary path is committed. `brd show` output carries no root path (checked in the trial), so `brd_show.jsonl` is
  committed as written.
- The placeholders `@ALPHA_ROOT@` and `@BETA_ROOT@` are not absolute paths: an unsubstituted fixture is refused by
  import (`ProjectRootNotFoundError`, 02.6.3 l. 17-19), so a broken substitution cannot pass silently.

### What the committed fixtures must hold

Checked by the engineer after generating and by the reviewer, against the files themselves:

- `brd_export_all.json` is exactly one line, `brd`'s stdout: `{"ok": true, "data": {"brd_export": 2, "projects": [...]}}`
  followed by `\n`, with exactly two `root_path` values, `@BETA_ROOT@` (first) and `@ALPHA_ROOT@` (second), and no
  other edit. `grep -c "$USER\|/tmp/\|/home/"` on it gives `0`.
- `brd_show.jsonl` is ten lines, each `{"ok": true, "data": {...}}`, in the order `Beta root`, `Beta child`, `Epic`,
  `Story`, `Task`, `Done step`, `Waiting`, `Open bug`, `Closed bug`, `Notes`. Same `grep` gives `0`.
- In the export: `Story` reads `"status": "blocked"`; `Waiting` reads `blocked` with one id in `blocked_by` that is in
  no project of the file; `Notes` has two tags; `refs` lists the three explicit references (`Epic`→`Notes`,
  `Task`→`Beta child`, `Closed bug`→`Done step`) and no `link` origin.

## Required outcome

### Behaviour the tests pin

1. **Import.** With an empty store (`tests/acceptance/conftest.py` `settings`: `tmp_path/data`), the working directory
   in a folder no project covers, and the two roots substituted by two existing empty folders under `tmp_path`,
   `unlit import <tmp_path file>` exits 0, stderr empty, one line on stdout, and its report reads:
   - `imported: 10, cards: 7, issues: 2, documents: 1, comments: 2, not_found_edges: 1`;
   - `projects`, in file order: `beta` with `registered: true, imported: 2, cards: 2, issues: 0, documents: 0,
     comments: 0`; `alpha` with `registered: true, imported: 8, cards: 5, issues: 2, documents: 1, comments: 2`;
     each `removed` all zeros; each `project` equal to the fixture's `project` object for that entry (id, name,
     substituted `root_path`, `created_at`).
   (`imported` is cards + issues + documents per project, as the trial's report showed; comments are counted apart.)
2. **Export equals the fixture.** `unlit export --all` then exits 0 with stderr empty, and its stdout **equals the
   substituted fixture text byte for byte**. Byte equality implies the parsed `data` is equal with no field stripped:
   ids, timestamps, statuses (`Story` and `Waiting` as `blocked`), `blocked_by` order, children order, document
   `content`, `content_hash` and `updated_at`, comments, tags, explicit refs.
3. **Show equals `brd`'s show.** With the working directory in the substituted `alpha` root, `unlit show <id>` of each
   of the ten entities exits 0, stderr empty, and its stdout equals the matching `brd_show.jsonl` line byte for byte
   (line plus `\n`). This covers: `origin: "link"` refs and `referenced_by` from descriptions, an issue body, a
   comment (`Open bug`→`Done step`) and a document's content; the derived `blocked` status and `blockers` list; the not-found blocker
   (`"status": "not-found"`, kind, project and title `null`); cross-project blockers and refs; the document read as
   `missing` from its backup.

### Error paths

No new error path. This subtask asserts success only; every refusal of `import` is pinned by 02.6.2/02.6.3's tests.
If either test fails, the failure is an `unlit` difference from `brd`, fixed in `unlit/` with a test in the tier of the
code changed (rule in `logic/` → unit; adapter → adapter unit test on a real SQLite file; service → use-case table
row), then this acceptance test turns green unchanged.

## Tests

All in one new file, `tests/acceptance/test_brd_snapshot.py` (`xarch where`: test, acceptance tier, may not import
fakes, test code from `tests/acceptance/` only). Tier: **acceptance**, because each test builds the app through
`bootstrap/` (the `client` fixture), runs one command with its arguments, and asserts parsed output and exit code
(`testing.md` §3.4 litmus). No other tier applies: no unit, use case or adapter changes.

Helpers redefined in the file (test files do not import each other; `conftest.py` holds builders only, `testing.md`
§8.1, §8.3): `FIXTURES = Path(__file__).parent / "fixtures"`; `_board(tmp_path) -> tuple[Path, Path, Path]` that makes
`tmp_path/"alpha"` and `tmp_path/"beta"` (empty), reads `brd_export_all.json` as UTF-8 text, replaces
`"@ALPHA_ROOT@"` and `"@BETA_ROOT@"` with `json.dumps(str(folder))` of each (so any character a path holds is escaped
as JSON), writes the result to `tmp_path/"brd_export_all.json"`, and returns that file and the two roots; a module
constant or helper giving the substituted text for comparison.

| Test | Asserts | Why this tier |
|---|---|---|
| `test_a_brd_export_all_snapshot_imports_into_an_empty_store_and_exports_back_byte_for_byte` | Outcome 1 (the whole report, as above) then outcome 2 (`export --all` stdout `==` substituted text; exit 0; stderr `""`) | one command chain through the real wiring and a real store; the only tier that can see the stdout bytes |
| `test_each_entity_shows_what_brd_showed_after_the_import` | Table, one `pytest.param` per `brd_show.jsonl` line, `id` = the entity's title in kebab case (`beta-root`, `beta-child`, `epic`, `story`, `task`, `done-step`, `waiting`, `open-bug`, `closed-bug`, `notes`); each row: import (exit 0), chdir to the alpha root (`monkeypatch.chdir`), `show <id from the line>`; stdout `==` the line; exit 0; stderr `""` | the derived status, link reindexing and not-found edge are only observable through `show` end to end |

Row parameters hold the line's index and title, not the file's content, so collection does not read the fixture
before the test runs; the row reads its line inside the test. Names state outcomes; no `#` comments; line length 140.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green with this subtask alone.

## Decisions recorded

- **Two fixtures, not one.** The card fixes the export fixture; `brd show` lines are added because equality of exports
  cannot see link references or the not-found blocker's reading. Both are `brd`'s real output.
- **Byte equality, not parsed equality.** Both tools print `json.dumps` of the same key order
  (`brd:src/brd/output.py` `print_result`; `unlit/cli/terminal.py` `render`) and the trial was byte-equal; the
  stronger check costs nothing. Parsed equality follows from it.
- **Empty project roots in the test.** With no `notes.md` on disk, export serves the content from the imported backup
  and leaves `content_hash`/`updated_at` alone; a source file with other content would change all three by the sync
  rule (`unlit/modules/board/application/logic/sync_step.py`).
- **Generator not committed.** It needs `brd`'s source, which the suite must not require (design l. 91: a run of
  `brd` beside `unlit` is not a test the suite can run). The recipe lives in this spec.
- **No `brd`-side `--pretty` checks.** `export --pretty` and `import --pretty` are pinned by 02.6.1-02.6.3.

## Out of scope

- Any change of import or export behaviour (02.6.2, 02.6.3); a new accepted shape.
- Format 1 and bare tree snapshots written by `brd` (accepted by 02.6.3 on hand-built inputs; the card asks only for
  `export --all`).
- Replacing a non-empty project with a `brd` snapshot (02.6.3); this test imports into an empty store only.
- Running `brd` from the test suite, or a side-by-side parity script (phase 04, item 4.1; design l. 91).
- `prompt`, the help epilog, the README, and the sweep of `brd`'s CLI tests (story 7, design l. 188-189).
- Editing `docs/project/testing.md` §7 to mention committed fixtures: the maintainer's call, noted in the report.

## For the planner

- One task: generate the fixtures with the recipe, write the test file, run the three gates, commit fixtures and test
  together. Expected to pass without touching `unlit/`. If a row fails, add a task per difference, each fixing
  `unlit/` with its own failing test in the owning tier first, and never editing the fixtures.
- Review Focus candidates: a temporary path holding a character JSON escapes (the `json.dumps` substitution covers
  it); the import run from a folder under no project (it must still succeed: placement by record ignores the working
  directory); `show` run from the `beta` root instead of `alpha` (global; same output); a fixture regenerated later
  with new ids (the tests read every id from the fixtures, none is written into the test); the export run twice
  (a second `export --all` must give the same bytes: the sync must not touch a `missing` document).

---

# 02.6.4 acceptance: a `brd export --all` snapshot imports without loss — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Commit two fixtures written by the real `brd` (`export --all` and `show` of ten entities) and one acceptance test file proving `unlit import` then `unlit export --all` / `unlit show` reproduce them byte for byte.

**Architecture:** Tests and fixtures only, no change under `unlit/`. The test reads the committed export fixture as text, puts two `tmp_path` folders in place of the `@ALPHA_ROOT@`/`@BETA_ROOT@` placeholders with `json.dumps`, writes the result into `tmp_path`, imports it through the `client` fixture (`tests/acceptance/conftest.py`, the app built by `bootstrap/`), and compares stdout with the fixture text.

**Tech Stack:** Python 3.13, pytest, Typer `CliRunner` (through the existing `client` fixture), `brd` source at `/home/mtts/Code/brd` `b2635ed` (read-only, run once to generate the fixtures).

**Spec:** `docs/superpowers/specs/02-6-4-acceptance-a-75038d45.md` (prepended above).

## Global Constraints

- Tests and fixtures only. If a test fails, fix `unlit/` with its own failing test in the owning tier first. Never edit the fixtures or the check.
- Do not touch the `brd` repository or `brd`'s data. Run `brd` from its source with `PYTHONPATH=/home/mtts/Code/brd/src`, the worktree's `.venv/bin/python`, and a temporary `XDG_DATA_HOME`. Never use the installed `brd`, and never run `uv run` inside `/home/mtts/Code/brd`.
- No `#` comments in `unlit/` or `tests/`. Docstrings state a contract only. No new runtime dependency. Line length 140.
- Run `uv run xarch where <path>` before each new file. All three were checked while planning: the test is "test, acceptance tier", both fixtures are "support, acceptance tier".
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green with this subtask alone. No baseline, no edit of `tests/architecture/test_rules.py`, no loosening of the profile.
- Do not push, do not run `uv tool install`, do not touch `~/.local`.
- The acceptance test never makes the command read a repository file: the test copies the fixture into `tmp_path` and imports that copy.

## Review Focus

1. **A project root holding a character JSON escapes** (`"` or `\`). Expected: the `json.dumps` substitution and `unlit`'s own `json.dumps` agree, so the export is still byte-equal. Pinned by the `a-folder-whose-name-json-escapes` row of the first test.
2. **Import run from a folder no project covers.** Expected: it succeeds, because placement by record ignores the working directory. Pinned by the first test, which runs from `<base>/away`. The trial also showed `export --all` succeeds from there.
3. **`show` run from the `beta` root instead of `alpha`.** Expected: the same bytes, because `show` is global. Pinned by `test_show_reads_the_same_from_the_beta_root_before_and_after_an_export`. Note from the trial: `show` from a folder no project covers fails with `ProjectNotFoundError`, which is outside this subtask, so no row runs `show` from there.
4. **The export run twice, or `show` after an export.** Expected: identical bytes. The sync must not touch a `missing` document's `content_hash`/`updated_at`. Pinned by the second `export --all` in the first test and by the `after` list in the beta-root test.
5. **Fixtures regenerated later with new ids.** Expected: the tests still pass, because every id is read from the fixtures. Pinned by Step 7's grep, which checks that the test file holds no UUID literal.

---

## File map

| File | Responsibility |
|---|---|
| Create `tests/acceptance/fixtures/brd_export_all.json` | `brd export --all` stdout, one line, roots replaced by `@BETA_ROOT@`, `@ALPHA_ROOT@` |
| Create `tests/acceptance/fixtures/brd_show.jsonl` | ten `brd show` stdout lines in spec order |
| Create `tests/acceptance/test_brd_snapshot.py` | the acceptance tests |

No `__init__.py` is needed in `fixtures/`: it holds data, not modules.

---

### Task 1: `brd` fixtures and the acceptance test that imports them without loss

**Files:**
- Create: `tests/acceptance/test_brd_snapshot.py`
- Create: `tests/acceptance/fixtures/brd_export_all.json` (generated)
- Create: `tests/acceptance/fixtures/brd_show.jsonl` (generated)

**Interfaces:**
- Consumes: the `client` fixture from `tests/acceptance/conftest.py`: `client(args: list[str], input: str | None = None)` returns a Typer `Result` with `.exit_code`, `.stdout`, `.stderr`. The store is empty, at `tmp_path/"data"`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Check the placements**

Run:
```bash
uv run xarch where tests/acceptance/test_brd_snapshot.py
uv run xarch where tests/acceptance/fixtures/brd_export_all.json
uv run xarch where tests/acceptance/fixtures/brd_show.jsonl
```
Expected: `test, acceptance tier` for the first, `support, acceptance tier` for the other two.

- [ ] **Step 2: Write the test file**

Create `tests/acceptance/test_brd_snapshot.py` with exactly:

```python
import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
EXPORT = "brd_export_all.json"
SHOWN = "brd_show.jsonl"
ENTITIES = ["Beta root", "Beta child", "Epic", "Story", "Task", "Done step", "Waiting", "Open bug", "Closed bug", "Notes"]
NONE_REMOVED = {"cards": 0, "issues": 0, "documents": 0, "comments": 0}


def _substituted(alpha: Path, beta: Path) -> str:
    text = (FIXTURES / EXPORT).read_text(encoding="utf-8")
    return text.replace('"@ALPHA_ROOT@"', json.dumps(str(alpha))).replace('"@BETA_ROOT@"', json.dumps(str(beta)))


def _board(base: Path) -> tuple[Path, Path, Path]:
    alpha, beta = base / "alpha", base / "beta"
    alpha.mkdir(parents=True)
    beta.mkdir()
    snapshot = base / EXPORT
    snapshot.write_text(_substituted(alpha, beta), encoding="utf-8")
    return snapshot, alpha, beta


def _shown() -> list[str]:
    return (FIXTURES / SHOWN).read_text(encoding="utf-8").splitlines(keepends=True)


def _away(base: Path, monkeypatch) -> Path:
    folder = base / "away"
    folder.mkdir()
    monkeypatch.chdir(folder)
    return folder


def _imported(client, snapshot: Path) -> dict:
    result = client(["import", str(snapshot)])
    assert (result.exit_code, result.stderr, result.stdout.count("\n")) == (0, "", 1)
    document = json.loads(result.stdout)
    assert (list(document), document["ok"]) == (["ok", "data"], True)
    return document["data"]


def _report(snapshot: Path) -> dict:
    beta, alpha = (entry["project"] for entry in json.loads(snapshot.read_text(encoding="utf-8"))["data"]["projects"])
    return {"imported": 10, "cards": 7, "issues": 2, "documents": 1, "comments": 2, "projects": [
        {"project": beta, "registered": True, "imported": 2, "cards": 2, "issues": 0, "documents": 0, "comments": 0,
         "removed": NONE_REMOVED},
        {"project": alpha, "registered": True, "imported": 8, "cards": 5, "issues": 2, "documents": 1, "comments": 2,
         "removed": NONE_REMOVED}], "not_found_edges": 1}


@pytest.mark.parametrize("folder", [
    pytest.param("plain", id="a-plain-temporary-folder"),
    pytest.param('a "quoted" \\ folder', id="a-folder-whose-name-json-escapes"),
])
def test_a_brd_export_all_snapshot_imports_into_an_empty_store_and_exports_back_byte_for_byte(client, tmp_path: Path, monkeypatch,
                                                                                               folder: str):
    snapshot, alpha, beta = _board(tmp_path / folder)
    _away(tmp_path / folder, monkeypatch)
    report = _imported(client, snapshot)
    first, second = client(["export", "--all"]), client(["export", "--all"])
    assert (report, [entry["project"]["root_path"] for entry in report["projects"]]) == (_report(snapshot), [str(beta), str(alpha)])
    assert (first.exit_code, first.stderr, first.stdout, second.exit_code, second.stderr, second.stdout) == (
        0, "", _substituted(alpha, beta), 0, "", _substituted(alpha, beta))


@pytest.mark.parametrize("index, title", [
    pytest.param(index, title, id=title.lower().replace(" ", "-")) for index, title in enumerate(ENTITIES)])
def test_each_entity_shows_what_brd_showed_after_the_import(client, tmp_path: Path, monkeypatch, index: int, title: str):
    snapshot, alpha, _ = _board(tmp_path)
    _imported(client, snapshot)
    line = _shown()[index]
    entity = json.loads(line)["data"]
    monkeypatch.chdir(alpha)
    result = client(["show", entity["id"]])
    assert (entity["title"], result.exit_code, result.stderr, result.stdout) == (title, 0, "", line)


def test_show_reads_the_same_from_the_beta_root_before_and_after_an_export(client, tmp_path: Path, monkeypatch):
    snapshot, _, beta = _board(tmp_path)
    _imported(client, snapshot)
    lines = _shown()
    ids = [json.loads(line)["data"]["id"] for line in lines]
    monkeypatch.chdir(beta)
    before = [client(["show", entity]).stdout for entity in ids]
    exported = client(["export", "--all"])
    after = [client(["show", entity]).stdout for entity in ids]
    assert (len(lines), exported.exit_code, before, after) == (len(ENTITIES), 0, lines, lines)
```

Notes on the code:
- `_substituted` replaces the quoted placeholders `"@ALPHA_ROOT@"` with `json.dumps(str(folder))`, so a quote or backslash in a path is escaped the way `unlit`'s `json.dumps` escapes it.
- `_report` builds the expected report from the substituted snapshot's own `project` objects (id, name, root, `created_at`), so no id is written into the test.
- A row parameter is only `(index, title)`. The fixture is read inside the test, never at collection.
- `assert entity["title"] == title` (in the tuple) catches a fixture whose lines are out of order.

- [ ] **Step 3: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/acceptance/test_brd_snapshot.py`
Expected: FAIL, all 13 tests, with `FileNotFoundError: ... tests/acceptance/fixtures/brd_export_all.json` (the fixtures do not exist yet).

- [ ] **Step 4: Write the generator in a scratch folder outside the repository**

From the worktree root:
```bash
uv sync
mkdir -p /tmp/brd-fixture-gen
```
(`brd` imports `typer` from the worktree's `.venv`.)

Create `/tmp/brd-fixture-gen/gen.sh` with exactly this content. It is the spec's recipe with the repository and output folder passed as arguments, so it can run from the scratch folder:

```bash
#!/usr/bin/env bash
set -euo pipefail
REPO="$1"; OUT="$2"
W="$(mktemp -d)"; mkdir -p "$W/xdg" "$W/alpha" "$W/beta" "$W/gamma"
PY="$REPO/.venv/bin/python"
brd() { PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/home/mtts/Code/brd/src XDG_DATA_HOME="$W/xdg" "$PY" -c 'from brd.cli import app; app()' "$@"; }
id() { "$PY" -c 'import json,sys; print(json.load(sys.stdin)["data"]["id"])'; }
cd "$W/gamma"; brd init --name gamma >/dev/null
G=$(brd add --title "Gamma card" | id)
cd "$W/beta"; brd init --name beta >/dev/null
B1=$(brd add --title "Beta root" | id)
B2=$(brd add --title "Beta child" --description "under beta root" --parent "$B1" | id)
brd update "$B2" --status done >/dev/null
cd "$W/alpha"; brd init --name alpha >/dev/null
E=$(brd add --title "Epic" | id)
S=$(brd add --title "Story" --description "see [[$B1]] and [[notes]]" --parent "$E" --blocked-by "$B1" | id)
T=$(brd add --title "Task" --parent "$S" | id)
brd update "$T" --status in_progress >/dev/null
D=$(brd add --title "Done step" --parent "$E" | id)
brd update "$D" --status done >/dev/null
I1=$(brd issue open --title "Open bug" --body "breaks [[$T]]" --blocks "$S" | id)
I2=$(brd issue open --title "Closed bug" --ref "$D" | id)
brd issue close "$I2" --reason wontfix >/dev/null
brd comment add "$S" "waiting on [[notes]]" --author tester >/dev/null
brd comment add "$I1" "repro steps near [[$D]]" --author tester >/dev/null
printf '# Notes\n\nPlan for [[%s]].\n' "$E" > "$W/alpha/notes.md"
N=$(brd doc add notes.md --title "Notes" --tag design --tag plan | id)
brd ref add "$E" "$N" >/dev/null
brd ref add "$T" "$B2" >/dev/null
brd block "$E" --by "$I2" >/dev/null
WT=$(brd add --title "Waiting" --blocked-by "$G" | id)
brd forget "$W/gamma" >/dev/null
brd export --all > "$W/export.json"
rm "$W/alpha/notes.md"
for x in "$B1" "$B2" "$E" "$S" "$T" "$D" "$WT" "$I1" "$I2" "$N"; do brd show "$x" >> "$W/show.jsonl"; done
mkdir -p "$OUT"
sed -e "s#\"$W/alpha\"#\"@ALPHA_ROOT@\"#; s#\"$W/beta\"#\"@BETA_ROOT@\"#" "$W/export.json" > "$OUT/brd_export_all.json"
cp "$W/show.jsonl" "$OUT/brd_show.jsonl"
```

- [ ] **Step 5: Generate the fixtures**

From the worktree root:
```bash
bash /tmp/brd-fixture-gen/gen.sh "$(git rev-parse --show-toplevel)" "$(git rev-parse --show-toplevel)/tests/acceptance/fixtures"
git -C /home/mtts/Code/brd status --short
```
Expected: the script exits 0 and writes the two files. `git status` in `brd` prints nothing: its repository is untouched.

- [ ] **Step 6: Check the fixtures hold what the spec requires**

```bash
F=tests/acceptance/fixtures
wc -l $F/brd_export_all.json $F/brd_show.jsonl
grep -c "$USER\|/tmp/\|/home/" $F/brd_export_all.json $F/brd_show.jsonl
grep -o '"root_path": "[^"]*"' $F/brd_export_all.json
.venv/bin/python - <<'PY'
import json
export = json.load(open("tests/acceptance/fixtures/brd_export_all.json"))
assert list(export) == ["ok", "data"] and export["ok"] is True and export["data"]["brd_export"] == 2
beta, alpha = export["data"]["projects"]
assert (beta["project"]["name"], alpha["project"]["name"]) == ("beta", "alpha")
def walk(nodes):
    for node in nodes:
        yield node
        yield from walk(node["children"])
cards = {c["title"]: c for c in walk(alpha["cards"])}
assert cards["Story"]["status"] == "blocked" and cards["Waiting"]["status"] == "blocked"
known = {c["id"] for e in export["data"]["projects"] for c in walk(e["cards"])} | {i["id"] for e in export["data"]["projects"] for i in e["issues"]}
assert len(cards["Waiting"]["blocked_by"]) == 1 and cards["Waiting"]["blocked_by"][0] not in known
assert len(alpha["documents"]) == 1 and len(alpha["tags"]) == 2
refs = alpha["refs"] + beta["refs"]
assert len(refs) == 3 and all(r.get("origin") != "link" for r in refs)
lines = open("tests/acceptance/fixtures/brd_show.jsonl").read().splitlines()
assert [json.loads(l)["data"]["title"] for l in lines] == ["Beta root", "Beta child", "Epic", "Story", "Task", "Done step", "Waiting", "Open bug", "Closed bug", "Notes"]
assert all(json.loads(l)["ok"] is True for l in lines)
print("fixtures ok")
PY
```
Expected: `1` line for the export, `10` for the show file. The grep count is `0` for both files. The two roots are `"@BETA_ROOT@"` then `"@ALPHA_ROOT@"`. Then `fixtures ok`.
If a `tags` or `refs` key is shaped differently from what this check assumes (for example tags listed per document), read the file and confirm the spec's facts by hand: `Notes` has tags `design` and `plan`, and there are three explicit refs. Do not edit the fixture.

- [ ] **Step 7: Run the tests to see them pass, and check no id is hard-coded**

Run:
```bash
timeout 300 uv run pytest -q tests/acceptance/test_brd_snapshot.py
grep -cE '[0-9a-f]{8}-[0-9a-f]{4}-' tests/acceptance/test_brd_snapshot.py
```
Expected: `13 passed`, then grep prints `0`.
(This was the result of a trial run while planning, with `unlit` at `68aa227`.) If a test fails, stop: the failure is an `unlit` difference from `brd`. Add a task that fixes `unlit/` with a failing test in the owning tier (`logic/` rule → unit, adapter → adapter test on a real SQLite file, service → use-case table row). Then this file turns green unchanged. Never edit a fixture or this test to match `unlit`.

- [ ] **Step 8: Run the three gates**

```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all pass (trial: `3181 passed`, `All checks passed!`, `OK: no violations`).

- [ ] **Step 9: Remove the scratch generator and commit**

```bash
rm -r /tmp/brd-fixture-gen
git add tests/acceptance/test_brd_snapshot.py tests/acceptance/fixtures/brd_export_all.json tests/acceptance/fixtures/brd_show.jsonl
git commit -m "test: a board exported by brd export --all imports without loss: export and show byte-equal to brd's own output"
```

---

## Self-review

- Spec coverage: fixture generation and the checks on what the fixtures hold (Steps 4-6). Outcome 1, the full report, and outcome 2, export byte-equal: first test. Outcome 3, show byte-equal per entity: second test. Gates: Step 8. The `testing.md` §7 conflict is resolved as the spec says: the import reads a `tmp_path` copy. Noting §7 for the maintainer belongs in the report.
- Review Focus lines 1-5 each have their test or check in Task 1.
- Names: `_board`, `_substituted`, `_shown`, `_imported`, `_report`, `_away` are each defined once and used with the same signatures. The test names in the spec's table are used verbatim. One test is added for Review Focus 3/4.
<!-- task-pipeline: validated -->
