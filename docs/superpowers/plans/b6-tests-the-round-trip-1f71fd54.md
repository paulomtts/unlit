STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# B6 tests: the round trip of `plan check`, `plan apply` and `unlit check`: design spec

Card `1f71fd54` (M10, plan Task 12 / B6). Parent design spec:
`docs/unlit-plan-v2-spec:docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md` (below "the design"). Parent plan:
`docs/unlit-plan-v2-spec:docs/superpowers/plans/2026-12-16-unlit-plan-v2.md` (below "the plan"), Task 12, lines
624-656.

## 0. Step limit (read first)

In every step of this card (plan, implement, review) **never run the whole suite** (`uv run pytest -q -n 4`) and never
a whole folder such as `tests/`, `tests/acceptance/` or `tests/modules/`. A step has a 30-minute limit, and the whole
suite with the run's temp folder on disk does not fit in it. Steps of two earlier milestones were killed for this. Run
only:

- `uv run pytest -q tests/acceptance/test_plan.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. This rule wins over any methodology text and over the
plan's "Global Constraints" line 21 ("Gates, all green after every task").

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. Goal

One new acceptance test file, `tests/acceptance/test_plan.py`, that proves through the real wiring:

- **V14** (the design, section 3, lines 61-62; section 6, decision "STRUCTURE and `unlit check` are held twice, not
  shared", lines 167-174): the rule STRUCTURE and `unlit check` agree in both directions. Every file of the table
  that `plan check` accepts passes `unlit check` once applied; every shape `unlit check` refuses on a board made by
  hand gives a STRUCTURE finding when written as a file. A change to one side that the other does not follow turns
  the test red (line 173-174).
- **V11** (lines 55-57): the apply is idempotent by the `Plan-Key` trailer; a second apply creates nothing; a key the
  file no longer has is reported `unplanned`; the apply never updates and never deletes a card (section 9, lines
  237-238).
- In passing, **V13** (line 60, `--dry-run` writes nothing), **V2** (strict reading, a trailing comma is a problem at
  `$`) and **V1** (`plan check` reads no board).

No app code changes. Expected result: green on the code of plan Tasks 7 to 11 (HEAD `d900df40`). A probe run while
writing this spec confirmed every behaviour in section 4 against that code.

## 2. What already exists (consumed, not changed)

Commands, each run with `CliRunner().invoke(app.cli, args, obj=app)` and its stdout parsed as JSON:

- `plan check PROPOSAL`: accepted → exit 0, `{"ok": true, "data": {"proposal", "findings": [], "metrics"}}`;
  findings → exit 1, `error.type == "ProposalInvalid"`, `error.findings == [{"rule", "path", "message"}]`,
  `error.metrics` null when STRUCTURE reported; not JSON → exit 1, `error.type == "ProposalMalformed"`,
  `error.problems == [{"path": "$", "message": "not JSON: ..."}]` (the design, section 8, lines 201-208).
- `plan apply PROPOSAL [--repo-dir DIR] [--dry-run]`: passed → exit 0, `data == {"milestone_id", "created",
  "blocked", "kept", "unplanned", "check": "passed"}`; refused by the shape check → exit 1, `error.type` the check's
  kind (`CardShapeError`), with `error.milestone_id` and `error.created` and **no** `unplanned` (lines 213-215); an
  invalid file → the `plan check` envelope, nothing written. `--dry-run` → exit 0, `data == {"would_create":
  [{"key", "title", "parent", "blocked_by"}], "would_block", "kept", "unplanned"}` (lines 210-212).
- Keys as printed: `created`, `kept` and `unplanned` hold full plan keys `<slug>/<key>` (for slug `x`: `"x/m"`,
  `"x/t1"`); `would_create[].key` holds the bare file key (`"t1"`).
- `check [MILESTONE] --repo-dir DIR`: passed → exit 0, `data == {"milestones": [{"milestone_id", "title"}]}`;
  refused → exit 3, `error.type == "CardShapeError"` (the design, line 220; `tests/acceptance/test_check.py:80-94`).
- `init`, `add --title T [--parent ID]` (`data.id`), `block DEP --by BLOCKER`, `tree` (`data` a list of root cards
  with nested `children`; `[]` on an empty board).

The proposal file format is the design, section 5: a JSON object with exactly `slug`, `spec`, `requirements`,
`cards`; each card `key`, `title`, `description`, `parent` (`null` for the milestone), `blocked_by`; a subtask also
`files`, `est_lines`, `kind`, `spec_refs`.

## 3. Test-local helpers (in `tests/acceptance/test_plan.py`)

`xarch where tests/acceptance/test_plan.py` answers: test, acceptance tier, may not import fakes, test code from
`tests/acceptance/` only. The helpers `repo`, `app`, `invoke`, `init`, `add`, `block` of
`tests/acceptance/test_check.py:19-60` are not shared (`tests/acceptance/conftest.py` holds only `settings` and
`client`), so this file writes its own copies; `tests/modules/planning/builders.py` may not be imported. Helpers:

- fixtures `repo` (a git repository under `tmp_path`, one commit, `monkeypatch.chdir` into it) and `app`
  (`build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}))`);
- `invoke(app, *args) -> tuple[int, dict]`, `init`, `add`, `block` as in `test_check.py`;
- proposal builders that return plain dicts: `card(key, parent, blocked_by=())`, `subtask(key, parent,
  blocked_by=())` (files `[f"unlit/{key}.py"]`, `est_lines` 50, `kind` `"behavior"`, `spec_refs` `[]`),
  `story(key, blocked_by=())` (the story and its two chained subtasks `<key>1`, `<key>2`), `proposal(*cards)` (slug
  `"x"`, spec `"docs/spec.md"`, requirements `[]`), and `write(path, document)` (`json.dumps` to a file under
  `tmp_path`). Distinct file per subtask keeps OVERLAP silent; empty `requirements` and `spec_refs` keep COVERAGE
  silent; kind `behavior` keeps DOCS-AFTER-CODE silent; est 50 and one file keep SIZE silent;
- `ids(tree_data) -> set[str]`: every card id in a `tree` answer, walked through `children` (a helper, so the tests
  themselves have no loop).

Board-by-hand builders for the refused shapes are module-level functions `(app) -> str` returning the milestone id,
so the table names a function per row and the test body has no branch.

## 4. Observable behaviour the tests pin

### 4.1 `test_a_file_the_check_accepts_passes_unlit_check_once_applied`

Table, three rows (`pytest.param(..., id=...)`):

| id | file |
|---|---|
| `one-story-three-chained` | milestone `m`; story `s`; subtasks `t1`, `t2` blocked by `t1`, `t3` blocked by `t2` |
| `a-then-b-beside-c` | stories `a`, `b` blocked by `a`, `c` with no blocker; two chained subtasks each |
| `diamond` | stories `a`, `b` and `c` blocked by `a`, `d` blocked by `b` and `c`; two chained subtasks each |

Given an initialised board and the file; when `plan check`, `plan apply`, then `check <milestone_id>`; then
`plan check` exits 0 with `findings == []`, `plan apply` exits 0 with `data.check == "passed"`, and `check` exits 0
with `data.milestones == [{"milestone_id": <the apply's milestone_id>, "title": <the milestone's title>}]`.

### 4.2 `test_a_shape_unlit_check_refuses_is_a_structure_finding_as_a_file`

Table, three rows; each row carries a board builder, a file and the expected STRUCTURE finding's path:

| id | board by hand (`add`, `block`) | file | expected finding |
|---|---|---|---|
| `subtasks-not-chained` | milestone, story, two subtasks, no edge | same | `STRUCTURE` at `cards[3].blocked_by` |
| `card-under-a-subtask` | milestone, story, subtask, a card under the subtask | same | `STRUCTURE` at `cards[3].parent` |
| `story-without-subtask` | milestone, story with one subtask, a second story with none | same | `STRUCTURE` at `cards[2]` |

Given one initialised board holding the hand-built milestone, and the file of the same shape (cards in the order the
table lists them, so the finding paths hold). When `check <hand milestone id>`, `plan check FILE`, `plan apply FILE`, then `tree`; then `check` exits 3 with
`CardShapeError`; `plan check` exits 1 with `error.type == "ProposalInvalid"` and
`[(f["rule"], f["path"]) for f in findings]` equal to the one expected pair (STRUCTURE suppresses every other rule,
the design, section 6, lines 151-154); `plan apply` exits 1 with `ProposalInvalid`; and the card ids of `tree` after
the apply equal those before it (the apply created nothing).

The card paths and the board refusals were confirmed by probe: all three hand-built boards give `CardShapeError`
exit 3. If a later change makes `check` accept one of them, that is a parity finding in `runs`, to report, never to
make green by changing the table.

### 4.3 `test_the_same_file_twice_creates_nothing_the_second_time`

Given the `a-then-b-beside-c` file applied once; when applied again; then the second apply exits 0 with
`created == []`, `blocked == []`, `kept` equal to the first apply's `created` (as a set), `check == "passed"`, the
same `milestone_id`, and the whole `tree` answer (ids, titles, descriptions, `updated_at`) equal to the one taken
between the two applies.

### 4.4 `test_a_dry_run_leaves_the_board_empty`

Given an initialised, empty board and an accepted file; when `plan apply --dry-run`; then exit 0, the `key`s of
`would_create` are every key of the file in file order, `kept == []`, `unplanned == []`, and `tree` answers
`data == []`.

### 4.5 `test_a_file_edited_by_hand`

Two parts in one test (no branch between them):

1. A file whose text is a proposal with a trailing comma (`json.dumps(document)[:-1] + ",}"`): `plan check` exits 1
   with `ProposalMalformed` and `[p["path"] for p in problems] == ["$"]`; `plan apply` of it exits 1 with
   `ProposalMalformed`; `tree` answers `[]`.
2. The `one-story-three-chained` file applied (exit 0); then the last subtask's key renamed `t3` → `t3b` in the file
   (title and edges unchanged). Then:
   - `plan apply --dry-run` exits 0 with `[c["key"] for c in would_create] == ["t3b"]` and
     `unplanned == ["x/t3"]`;
   - `plan apply` creates exactly one card: `error.created == ["x/t3b"]`. The apply then exits **1** with
     `CardShapeError`, because the kept card `t3` still sits after `t2`, so `t2` blocks two siblings; that is V11
     (never delete) and V12 (the shape check's refusal is the command's failure) working together, and the failure
     envelope carries no `unplanned` (the design, lines 213-215), which is why `unplanned` is read from the dry run;
   - `tree` holds every card id it held before the second apply, plus exactly one new id.

This deviates from the card's wording only in where `unplanned` is observed and in the exit code of the second apply;
both follow from the design as written. The test asserts the exit and type exactly, so a change to either side shows.

### 4.6 `test_plan_check_needs_no_project`

Given a fresh `app` whose data folder was never initialised and the current directory a plain `tmp_path` subfolder
(no git repository, no `init`); when `plan check FILE` on the `one-story-three-chained` file; then exit 0 with
`findings == []`.

## 5. Tests, with their tier

All six tests are in `tests/acceptance/test_plan.py`, tier **acceptance**: each builds the app with `bootstrap/`,
runs commands with their arguments, and asserts parsed output and exit codes (the `xarch where` litmus). Nothing is
faked: git runs for real in `tmp_path` as in `test_check.py`, and the planning ports (`ProposalFiles`, `PlanBoard`)
are no edge. The two table tests follow the project's table shape: `@pytest.mark.parametrize` over
`pytest.param(..., id=...)`, no `if`/`for`/`while`/`try`/`match` in the test body.

| Test | Proves |
|---|---|
| `test_a_file_the_check_accepts_passes_unlit_check_once_applied` | V14, direction file → board |
| `test_a_shape_unlit_check_refuses_is_a_structure_finding_as_a_file` | V14, direction board → file; V10 refusal writes nothing |
| `test_the_same_file_twice_creates_nothing_the_second_time` | V11 idempotence, no update |
| `test_a_dry_run_leaves_the_board_empty` | V13 |
| `test_a_file_edited_by_hand` | V2 at `$`; V11 rename → one card, `unplanned`, no delete |
| `test_plan_check_needs_no_project` | V1 reads no board |

## 6. Constraints (inherited)

- No app code; one test file of about 200 lines, at most about 300 (the plan, line 626; `CLAUDE.md` "Cutting cards").
- No `#` comments (tool directives stay); docstrings state the contract only.
- No Fake* class, no mock, no import from `tests/fakes/` or `tests/modules/`.
- Temporary files only under `tmp_path`; never `/tmp` or `/dev/shm` by name. No assertion on the wall clock
  (`updated_at` is compared only for equality between two `tree` answers, never against a clock).
- Never edit `tests/recordings/` or `/home/mtts/Code/agent-manager-pin`; no change to `runs`, `runstore`, `workflow`.
- A failing test is a finding in the code of Tasks 7 to 11: fix it there with a test in that module's own tier,
  keeping the card under about 300 lines; if the fix is large, escalate. Never loosen a guard, gate or test.
- Commit line: `tests: a proposal the check accepts, applied, passes unlit check`.

## 7. Out of scope

- New app behaviour; any change to `unlit check`, to `runs` or to the `plan` commands' envelopes (for example adding
  `unplanned` to the shape-check failure envelope).
- Moving the acceptance helpers to `tests/acceptance/conftest.py` (they are not shared today).
- The board refusing half-way (`PlanBoardRefused`): covered in the module and CLI tiers of Tasks 10 and 11.
- The rules other than STRUCTURE (FILES, SIZE, OVERLAP, DOCS-AFTER-CODE, COVERAGE) and the metrics: Tasks 2-6.
- Documentation and the handover note: Task 13 (F1), the sibling card after this one.

---

# B6 tests: the round trip of `plan check`, `plan apply` and `unlit check` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One acceptance test file, `tests/acceptance/test_plan.py`, proving through the real wiring that STRUCTURE and
`unlit check` agree both ways (V14), that `plan apply` is idempotent by plan key and never updates or deletes (V11),
and in passing V13 (`--dry-run` writes nothing), V2 (a trailing comma is a problem at `$`) and V1 (`plan check`
reads no board).

**Architecture:** Test-only card. The file builds the app with `bootstrap/` (`build_app`), runs real commands through
`typer.testing.CliRunner` against a real git repository and data folder under `tmp_path`, and asserts the parsed JSON
envelopes and exit codes. Proposal files are plain dicts written with `json.dumps`; refused board shapes are built by
hand with `add`/`block`. No app code changes.

**Tech Stack:** Python 3.13, pytest, typer `CliRunner`, git (subprocess), `uv`.

**Spec:** `docs/superpowers/specs/b6-tests-the-round-trip-1f71fd54.md` (prepended above). Parent design:
`docs/unlit-plan-v2-spec:docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`.

## Global Constraints

- STEP LIMIT: run only `uv run pytest -q tests/acceptance/test_plan.py`, `uv run ruff check`, `uv run xarch check --strict`; never the whole suite (`uv run pytest -q -n 4`) or a whole folder.
- No app code; one test file of about 200 lines, at most about 300 (the finished file is 224 lines).
- No `#` comments in `tests/` (tool directives stay); docstrings state the contract only.
- No Fake* class, no mock, no import from `tests/fakes/` or `tests/modules/`; test code from `tests/acceptance/` only (`xarch where`).
- Table tests: `@pytest.mark.parametrize("a, b, c", [pytest.param(..., id=...)])` (ruff `PT006` wants the names as one comma-separated string); no `if`/`for`/`while`/`try`/`match` in a test body.
- Temporary files only under `tmp_path`; never `/tmp` or `/dev/shm` by name. No assertion on the wall clock (`updated_at` compared only between two `tree` answers).
- Never edit `tests/recordings/` or `/home/mtts/Code/agent-manager-pin`; no change to `runs`, `runstore`, `workflow`.
- A failing test is a finding in the code of plan Tasks 7 to 11: fix it there with a test in that module's own tier; never loosen a guard, gate or test; if the fix is large, escalate.
- Commit line: `tests: a proposal the check accepts, applied, passes unlit check`.
- Ruff line length is 140.

## Deviation from the spec, found while planning (read before Task 1)

Spec section 4.4 says the `key`s of `would_create` are "every key of the file in file order". The code does not do
that, and the parent design says it should not: the design, section 9, line 232-233: "A pure function turns the
proposal and the keyed cards into ordered steps: the milestone, the stories with blockers first, then each story's
subtasks in chain order" (`unlit/modules/planning/application/logic/apply_plan.py:36-37`). For the
`a-then-b-beside-c` file the dry run answers `["m", "a", "b", "c", "a1", "a2", "b1", "b2", "c1", "c2"]`. The test
therefore asserts that step order literally. It still pins "every key of the file, once" and additionally pins the
design's order. This is the design as written, not a code defect; no app change.

Two Review Focus additions below were confirmed against HEAD `d900df40` while planning: `--dry-run` with no
`--repo-dir` reads the board of the current directory, a missing proposal file is `ProposalUnreadable` exit 1, and
`plan check` leaves the data folder uncreated. The whole finished file was run while planning: 10 passed, ruff and
`xarch check --strict` clean.

## Review Focus

1. `plan apply` with no `--repo-dir`, run from inside the repository: a person usually omits the flag; the board is the one of the current directory. Pinned in `test_a_dry_run_leaves_the_board_empty` (it passes no `--repo-dir`).
2. A proposal path that does not exist: exit 1, `ProposalUnreadable`, nothing written, no traceback. Pinned in `test_a_file_edited_by_hand` part 1.
3. `plan check` on a machine where unlit was never initialised must not create the data folder as a side effect (V1 "reads no board"). Pinned in `test_plan_check_needs_no_project` (`app.settings.data_dir.exists()` is `False` after).
4. `plan check` given a path relative to the current directory: a person types `unlit plan check proposal.json`. Pinned in `test_plan_check_needs_no_project` (it passes `"proposal.json"`).
5. A second identical apply must not touch any card (`updated_at`, title, description): V11 "never updates". Pinned in `test_the_same_file_twice_creates_nothing_the_second_time` by comparing the whole `tree` envelope.

---

### Task 1: `tests/acceptance/test_plan.py`, the round trip

One task: one test file, one commit, one reviewer gate. The file is built in four appends, each run on its own.

**Files:**
- Create: `tests/acceptance/test_plan.py`
- Read only (helpers copied from): `tests/acceptance/test_check.py:15-60`
- Read only (code under test): `unlit/cli/commands/plan.py`, `unlit/cli/commands/board.py:409-420` (the `tree` node shape), `unlit/modules/planning/application/logic/structure_rule.py`, `unlit/modules/planning/application/logic/apply_plan.py`

**Interfaces:**
- Consumes (CLI, no Python import of app code beyond `build_app`/`Settings`/`App`):
  - `plan check PROPOSAL` → exit 0 `{"ok": true, "data": {"proposal", "findings": [], "metrics"}}`; exit 1 `error.type` `ProposalInvalid` (`error.findings` list of `{"rule","path","message"}`), `ProposalMalformed` (`error.problems` list of `{"path","message"}`), `ProposalUnreadable`.
  - `plan apply PROPOSAL [--repo-dir DIR] [--dry-run]` → exit 0 `data == {"milestone_id","created","blocked","kept","unplanned","check": "passed"}`; shape refusal exit 1 `error.type == "CardShapeError"` with `error.milestone_id`, `error.created`; dry run exit 0 `data == {"would_create": [{"key","title","parent","blocked_by"}], "would_block","kept","unplanned"}`.
  - `check MILESTONE --repo-dir DIR` → exit 0 `{"ok": true, "data": {"milestones": [{"milestone_id","title"}]}}`; exit 3 `CardShapeError`.
  - `init`, `add --title T [--parent ID]` (`data.id`), `block DEP --by BLOCKER`, `tree` (`data`: list of nodes with `id`, `title`, `description`, `updated_at`, `children`, ...).
- Produces (module-level, test-local): fixtures `repo`, `app`; `invoke(app, *args) -> tuple[int, dict]`, `init(app) -> None`, `add(app, title, parent=None) -> str`, `block(app, dependent, blocker) -> None`, `card(key, parent, blocked_by=()) -> dict`, `subtask(key, parent, blocked_by=()) -> dict`, `story(key, blocked_by=()) -> list[dict]`, `proposal(*cards) -> dict`, `write(path, document) -> str`, `ids(nodes) -> set[str]`; constants `ONE_STORY`, `A_THEN_B_BESIDE_C`, `DIAMOND`; board builders `subtasks_not_chained`, `card_under_a_subtask`, `story_without_subtask` (each `(App) -> str`, the milestone id).

- [ ] **Step 1: Run the test file before it exists (RED)**

Run: `uv run pytest -q tests/acceptance/test_plan.py`
Expected: FAIL: `ERROR: file or directory not found: tests/acceptance/test_plan.py` (exit 4).

- [ ] **Step 2: Create the file with the helpers and the first table test (V14, file → board)**

Create `tests/acceptance/test_plan.py` with exactly:

```python
import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "README.md").write_text("base\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-m", "base")
    monkeypatch.chdir(root)
    return root


@pytest.fixture
def app(tmp_path: Path) -> App:
    return build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}))


def invoke(app: App, *args: str) -> tuple[int, dict]:
    result = CliRunner().invoke(app.cli, list(args), obj=app)
    return result.exit_code, json.loads(result.stdout)


def init(app: App) -> None:
    assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0


def add(app: App, title: str, parent: str | None = None) -> str:
    code, envelope = invoke(app, "add", "--title", title, *([] if parent is None else ["--parent", parent]))
    assert code == 0
    return envelope["data"]["id"]


def block(app: App, dependent: str, blocker: str) -> None:
    assert invoke(app, "block", dependent, "--by", blocker)[0] == 0


def card(key: str, parent: str | None, blocked_by: tuple[str, ...] = ()) -> dict:
    """A milestone or story card of a proposal: key `key`, title `Card <key>`, under `parent`."""
    return {"key": key, "title": f"Card {key}", "description": f"What {key} does.", "parent": parent,
            "blocked_by": list(blocked_by)}


def subtask(key: str, parent: str, blocked_by: tuple[str, ...] = ()) -> dict:
    """A subtask card that no rule but STRUCTURE can fault: one file of its own, 50 lines, kind behavior."""
    return card(key, parent, blocked_by) | {"files": [f"unlit/{key}.py"], "est_lines": 50, "kind": "behavior",
                                            "spec_refs": []}


def story(key: str, blocked_by: tuple[str, ...] = ()) -> list[dict]:
    """The story `key` under the milestone `m`, then its subtasks `<key>1` and `<key>2`, the second blocked by the first."""
    return [card(key, "m", blocked_by), subtask(f"{key}1", key), subtask(f"{key}2", key, (f"{key}1",))]


def proposal(*cards: dict) -> dict:
    """A proposal file's document with slug `x`, the given cards in order, and no requirement."""
    return {"slug": "x", "spec": "docs/spec.md", "requirements": [], "cards": list(cards)}


def write(path: Path, document: dict) -> str:
    path.write_text(json.dumps(document), encoding="utf-8")
    return str(path)


def ids(nodes: list[dict]) -> set[str]:
    """Every card id in a `tree` answer's data, children included."""
    return {node["id"] for node in nodes}.union(*(ids(node["children"]) for node in nodes))


ONE_STORY = proposal(card("m", None), card("s", "m"), subtask("t1", "s"), subtask("t2", "s", ("t1",)),
                     subtask("t3", "s", ("t2",)))
A_THEN_B_BESIDE_C = proposal(card("m", None), *story("a"), *story("b", ("a",)), *story("c"))
DIAMOND = proposal(card("m", None), *story("a"), *story("b", ("a",)), *story("c", ("a",)), *story("d", ("b", "c")))

@pytest.mark.parametrize("document", [
    pytest.param(ONE_STORY, id="one-story-three-chained"),
    pytest.param(A_THEN_B_BESIDE_C, id="a-then-b-beside-c"),
    pytest.param(DIAMOND, id="diamond"),
])
def test_a_file_the_check_accepts_passes_unlit_check_once_applied(app: App, repo: Path, tmp_path: Path,
                                                                  document: dict) -> None:
    init(app)
    path = write(tmp_path / "proposal.json", document)

    checked = invoke(app, "plan", "check", path)
    applied = invoke(app, "plan", "apply", path, "--repo-dir", str(repo))
    shape = invoke(app, "check", applied[1]["data"]["milestone_id"], "--repo-dir", str(repo))

    assert (checked[0], checked[1]["data"]["findings"]) == (0, [])
    assert (applied[0], applied[1]["data"]["check"]) == (0, "passed")
    assert shape == (0, {"ok": True, "data": {"milestones": [
        {"milestone_id": applied[1]["data"]["milestone_id"], "title": "Card m"}]}})
```

Why the builders look like this: a distinct file per subtask keeps OVERLAP silent; empty `requirements` and
`spec_refs` keep COVERAGE silent; kind `behavior` keeps DOCS-AFTER-CODE silent; 50 lines and one file keep SIZE silent.
So any finding is a STRUCTURE finding. `ids` recurses through `children` so test bodies have no loop.

- [ ] **Step 3: Run it**

Run: `uv run pytest -q tests/acceptance/test_plan.py`
Expected: `3 passed`. This test exercises code that already exists (plan Tasks 7 to 11); a FAIL here is a finding in
that code (see Global Constraints), not a reason to change the table.

- [ ] **Step 4: Add the import and the second table test (V14, board → file)**

In `tests/acceptance/test_plan.py`, after the line `import subprocess`, add the line:

```python
from collections.abc import Callable
```

Then append to the end of the file:

```python
def subtasks_not_chained(app: App) -> str:
    root = add(app, "Hand milestone")
    parent = add(app, "Hand story", root)
    add(app, "Hand first", parent)
    add(app, "Hand second", parent)
    return root


def card_under_a_subtask(app: App) -> str:
    root = add(app, "Hand milestone")
    leaf = add(app, "Hand subtask", add(app, "Hand story", root))
    add(app, "Hand card", leaf)
    return root


def story_without_subtask(app: App) -> str:
    root = add(app, "Hand milestone")
    add(app, "Hand subtask", add(app, "Hand story", root))
    add(app, "Hand bare story", root)
    return root

@pytest.mark.parametrize("build, document, path", [
    pytest.param(subtasks_not_chained,
                 proposal(card("m", None), card("s", "m"), subtask("t1", "s"), subtask("t2", "s")),
                 "cards[3].blocked_by", id="subtasks-not-chained"),
    pytest.param(card_under_a_subtask,
                 proposal(card("m", None), card("s", "m"), subtask("t1", "s"), card("c", "t1")),
                 "cards[3].parent", id="card-under-a-subtask"),
    pytest.param(story_without_subtask,
                 proposal(card("m", None), card("a", "m"), card("b", "m"), subtask("a1", "a")),
                 "cards[2]", id="story-without-subtask"),
])
def test_a_shape_unlit_check_refuses_is_a_structure_finding_as_a_file(
        app: App, repo: Path, tmp_path: Path, build: Callable[[App], str], document: dict, path: str) -> None:
    init(app)
    hand = build(app)
    file = write(tmp_path / "proposal.json", document)
    before = ids(invoke(app, "tree")[1]["data"])

    refused = invoke(app, "check", hand, "--repo-dir", str(repo))
    checked = invoke(app, "plan", "check", file)
    applied = invoke(app, "plan", "apply", file, "--repo-dir", str(repo))

    assert (refused[0], refused[1]["error"]["type"]) == (3, "CardShapeError")
    assert (checked[0], checked[1]["error"]["type"]) == (1, "ProposalInvalid")
    assert [(f["rule"], f["path"]) for f in checked[1]["error"]["findings"]] == [("STRUCTURE", path)]
    assert (applied[0], applied[1]["error"]["type"]) == (1, "ProposalInvalid")
    assert ids(invoke(app, "tree")[1]["data"]) == before
```

The card order of each file is chosen so the paths hold: in `story-without-subtask` the bare story `b` is `cards[2]`,
before `a`'s subtask `a1`. STRUCTURE suppresses every other rule, so exactly one finding is expected per row. If
`check` ever accepts one of the hand-built boards, that is a parity finding in `runs` to report, never to make green by
editing the table.

- [ ] **Step 5: Run it**

Run: `uv run pytest -q tests/acceptance/test_plan.py`
Expected: `6 passed`.

- [ ] **Step 6: Prove the table bites, then revert**

Temporarily change, in the `story-without-subtask` row, `"cards[2]", id="story-without-subtask"` to
`"cards[3]", id="story-without-subtask"`.

Run: `uv run pytest -q tests/acceptance/test_plan.py`
Expected: `1 failed, 5 passed`, the failure
`test_a_shape_unlit_check_refuses_is_a_structure_finding_as_a_file[story-without-subtask]`.

Change it back to `"cards[2]", id="story-without-subtask"`, run again, expect `6 passed`.

- [ ] **Step 7: Append the idempotence and dry-run tests (V11, V13)**

Append to the end of `tests/acceptance/test_plan.py`:

```python
def test_the_same_file_twice_creates_nothing_the_second_time(app: App, repo: Path, tmp_path: Path) -> None:
    init(app)
    path = write(tmp_path / "proposal.json", A_THEN_B_BESIDE_C)
    first = invoke(app, "plan", "apply", path, "--repo-dir", str(repo))[1]["data"]
    between = invoke(app, "tree")

    code, envelope = invoke(app, "plan", "apply", path, "--repo-dir", str(repo))

    second = envelope["data"]
    assert (code, second["created"], second["blocked"], second["check"]) == (0, [], [], "passed")
    assert (second["milestone_id"], set(second["kept"])) == (first["milestone_id"], set(first["created"]))
    assert invoke(app, "tree") == between


def test_a_dry_run_leaves_the_board_empty(app: App, repo: Path, tmp_path: Path) -> None:
    init(app)
    path = write(tmp_path / "proposal.json", A_THEN_B_BESIDE_C)

    code, envelope = invoke(app, "plan", "apply", path, "--dry-run")

    data = envelope["data"]
    keys = ["m", "a", "b", "c", "a1", "a2", "b1", "b2", "c1", "c2"]
    assert (code, [each["key"] for each in data["would_create"]], data["kept"], data["unplanned"]) == (0, keys, [], [])
    assert invoke(app, "tree") == (0, {"ok": True, "data": []})
```

The dry-run key order is the design's step order (milestone, stories with blockers first, then each story's subtasks
in chain order), not file order; see "Deviation from the spec" above. The dry run passes no `--repo-dir` on purpose
(Review Focus 1): the `repo` fixture has `chdir`-ed into the repository.

- [ ] **Step 8: Run them**

Run: `uv run pytest -q tests/acceptance/test_plan.py`
Expected: `8 passed`.

- [ ] **Step 9: Append the hand-edited-file and no-project tests (V2, V11 rename, V1)**

Append to the end of `tests/acceptance/test_plan.py`:

```python
def test_a_file_edited_by_hand(app: App, repo: Path, tmp_path: Path) -> None:
    init(app)
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps(ONE_STORY)[:-1] + ",}", encoding="utf-8")
    malformed = invoke(app, "plan", "check", str(broken))
    refused = invoke(app, "plan", "apply", str(broken), "--repo-dir", str(repo))
    assert (malformed[0], malformed[1]["error"]["type"]) == (1, "ProposalMalformed")
    assert [p["path"] for p in malformed[1]["error"]["problems"]] == ["$"]
    assert (refused[0], refused[1]["error"]["type"]) == (1, "ProposalMalformed")
    missing = invoke(app, "plan", "apply", str(tmp_path / "missing.json"), "--repo-dir", str(repo))
    assert (missing[0], missing[1]["error"]["type"]) == (1, "ProposalUnreadable")
    assert invoke(app, "tree")[1]["data"] == []

    path = tmp_path / "proposal.json"
    assert invoke(app, "plan", "apply", write(path, ONE_STORY), "--repo-dir", str(repo))[0] == 0
    before = ids(invoke(app, "tree")[1]["data"])
    renamed = proposal(*ONE_STORY["cards"][:4], subtask("t3b", "s", ("t2",)) | {"title": "Card t3"})
    write(path, renamed)

    preview = invoke(app, "plan", "apply", str(path), "--repo-dir", str(repo), "--dry-run")[1]["data"]
    code, envelope = invoke(app, "plan", "apply", str(path), "--repo-dir", str(repo))

    after = ids(invoke(app, "tree")[1]["data"])
    assert ([each["key"] for each in preview["would_create"]], preview["unplanned"]) == (["t3b"], ["x/t3"])
    assert (code, envelope["error"]["type"], envelope["error"]["created"]) == (1, "CardShapeError", ["x/t3b"])
    assert (before <= after, len(after - before)) == (True, 1)


def test_plan_check_needs_no_project(app: App, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    plain = tmp_path / "plain"
    plain.mkdir()
    monkeypatch.chdir(plain)
    write(plain / "proposal.json", ONE_STORY)

    code, envelope = invoke(app, "plan", "check", "proposal.json")

    assert (code, envelope["data"]["findings"], app.settings.data_dir.exists()) == (0, [], False)
```

Notes for the engineer: the trailing-comma text is `json.dumps(document)[:-1] + ",}"`, so the problem is at `$`. After
the rename, the second apply creates `x/t3b` and then the shape check refuses (exit 1, `CardShapeError`) because the
kept `t3` and the new `t3b` are both blocked by `t2`; that is V11 (never delete) and V12 together. The failure
envelope carries no `unplanned`, so `unplanned` is read from the dry run. `test_plan_check_needs_no_project` uses no
`repo` fixture and never calls `init`.

- [ ] **Step 10: Run the file, ruff and xarch**

Run: `uv run pytest -q tests/acceptance/test_plan.py`
Expected: `10 passed`.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: exit 0.

Run: `wc -l tests/acceptance/test_plan.py`
Expected: `224` (about 200, at most about 300). Do not run the whole suite or any whole folder.

- [ ] **Step 11: Commit**

```bash
git add tests/acceptance/test_plan.py
git commit -m "tests: a proposal the check accepts, applied, passes unlit check"
```

---

## Self-review

- **Spec coverage:** 4.1 → Step 2; 4.2 → Step 4; 4.3 and 4.4 → Step 7; 4.5 → Step 9 (part 1 and part 2); 4.6 → Step 9; section 3 helpers → Steps 2 and 4; section 6 constraints → Global Constraints; first line → line 1 of this file. Commit line → Step 11.
- **Placeholders:** none; every code step carries the full code, assembled and run while planning (10 passed).
- **Types:** `invoke` returns `(int, dict)` everywhere; board builders `(App) -> str`; `write` returns `str` used as a CLI argument; `ids` takes the `data` list of a `tree` answer.
- **Review Focus:** five lines, each pinned by an assertion in the steps above.
- **Spec deviation:** 4.4 file order → design step order, documented above.
<!-- task-pipeline: validated -->
