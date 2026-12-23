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
