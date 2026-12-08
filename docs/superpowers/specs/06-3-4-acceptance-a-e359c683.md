# 06.3.4 acceptance: a card run's checker loop through the real wiring

Card `e359c683-ddfd-4d68-b002-3f1b7bf360c4`, a subtask of story S3 (`49f241f5`). Parent design spec:
`git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (cited below as **M06** with
section and line). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, its part
"06.3.3 acceptance: the loop through the real wiring" (plan lines 267-286).

## 1. Goal

Prove, through the app that `unlit/bootstrap/` builds, with nothing faked inside the process, that one `run --card`
over a repository whose `unlit.toml` names a checker walks `check`, `fix`, `recheck` as M06 section 5.3 (lines
175-197) and section 6.3 (lines 235-251) say; and that the same card with no `[check]` table walks today's fourteen
phases (M06 section 9, line 325). The proof is four acceptance tests and two stand-ins (a checker and a fixer) that card
06.3.5 reuses for a milestone run.

This card changes no file under `unlit/`. It adds test code only, unless a test exposes a defect (section 8).

## 2. Where the card, the plan and the spec disagree

- The plan numbers this part 06.3.3 and the docs part 06.3.4; the board numbers this card 06.3.4. The board's numbering
  is used here; the content is the plan's part 06.3.3.
- M06 section 10 (line 353) and the plan (lines 284-285) list a fifth test,
  `test_a_finding_of_the_integrated_branch_is_fixed_before_the_final_verification`. The card moves it to card 06.3.5.
  This card writes only the four tests of section 5. The card does not contradict the spec here; it splits the row.
- M06 section 5.5 (lines 207-216) names a `CheckSettings` record. The amendment (M06 lines 11-14) and the code agree it
  does not exist: `WalkSubtask` carries `check_commands`, `max_fixes`, `protected`. Nothing in this card depends on it;
  the code wins.

## 3. Inherited constraints

- The findings document and what each exit means: M06 section 3, lines 60-91 (the table at 78-84). The checker stand-in
  must print exactly one JSON object with a `findings` list on every run; a silent success is *broken*, not clean
  (line 86-88).
- The brief of a report, which becomes the escalation's detail: M06 lines 104-117. It holds each finding's message and,
  with an attempt folder, ends `All of them: <log_dir>/findings.json`; the step writes `findings.json` into its attempt
  folder (lines 116-117).
- The checked `task`: M06 section 5.3, lines 177-197. Order: the fourteen phases with `check`, `fix`, `recheck` between
  `review` and `verify`. `check` clean skips to `verify` and the summary's `skipped` names `fix` and `recheck` (line
  190-191). `recheck` with findings goes back to `fix` until the fixer ran `max_fixes` times, then escalates at
  `recheck` with the brief as detail (lines 194-197).
- `FixResult` is `{"fixed": bool, "summary": str}`, strict (M06 line 170-171).
- `unlit.toml` is always protected (M06 line 223-224). A fixer that changes a protected path escalates the subtask at
  `fix`; nothing after `fix` runs (M06 lines 237-247). The detail is
  `the fixer changed protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were, then
  resume.` (M06 lines 239-240).
- `fix_committed_gate` fails a fix that leaves the tree dirty (M06 lines 242-243), so the fixer stand-in commits what it
  changes.
- The profile: `[check]` with `commands` (a list), `max_fixes` (1 to 5, default 2), `protected` (M06 section 7.1, lines
  257-273). There is no flag of `run`; the checker comes only from the profile (M06 line 272-273).
- No checker, no difference (M06 section 9, line 325-327); the envelope, exit codes, event line and its ten kinds are
  untouched (line 328-329); nothing under `tests/scenario/` is edited (line 330).
- Test tiers and the acceptance row: M06 section 10, line 353; tests follow `docs/project/testing.md`; no wall-clock
  assertion, no skip, no xfail, no private name.

## 4. The stand-ins

All files sit under `tests/acceptance/`. `uv run xarch where` places each new file there as acceptance tier (a test, or
"support"); none may import `tests/fakes/`. No file under `tests/scenario/` is edited; `tests/scenario/fake_claude.py`
is read and copied at run time. `tests/acceptance/test_card_recovery.py` is not edited.

### 4.1 The checker (`tests/acceptance/fake_checker.py`, copied into the test repository as `check.py`)

A standalone stdlib Python script. Run with its working folder set to the worktree (as `CheckService` runs it):

| State of its working folder | Stdout (one line) | Exit |
|---|---|---|
| the marker file `checked-ok` does not exist | `{"findings": [{"message": "the marker checked-ok is missing", "file": "check.py", "rule": "marker"}]}` | 1 |
| `checked-ok` exists | `{"findings": []}` | 0 |

- It writes nothing to disk (it leaves the tree clean, so `fix_committed_gate` never trips over it).
- The finding's `message` text is exported from the support module as a constant (`FINDING`) so tests assert on it
  without copying the string.
- The marker never exists on the base branch.

### 4.2 The fixer (`tests/acceptance/fake_fixer.py`, installed as the executable `claude` on `PATH`)

A standalone stdlib Python script, written to `<bin>/claude` with a `#!<sys.executable>` first line built in a string,
as `test_card_recovery.py` does, and made executable.

- It reads the brief exactly as `tests/scenario/fake_claude.py` does: the brief's path from the `-p` sentence
  `Read <path> and follow the instructions in it exactly.`; the phase from the head `# phase: <phase>\n# role: <role>`;
  the result path from the first non-blank line after `write your result as valid JSON to exactly this path:` in the
  `## Result contract` section. It reimplements these few lines; it does not import `tests/scenario/`.
- **Every phase other than `fix`:** it replaces itself (`os.execv`) with `sys.executable` running the run-time copy of
  `fake_claude.py` that sits beside it (`<bin>/fake_claude.py`), with its own arguments unchanged. Its working folder
  and environment are inherited unchanged.
- **The phase `fix`:** it acts on the environment variable `FAKE_FIXER_MODE`, which is never in the brief:

| `FAKE_FIXER_MODE` | What it does in its working folder | Result it writes |
|---|---|---|
| `mark` | creates `checked-ok`, `git add checked-ok`, `git commit -m "fix: add the marker"` | `{"fixed": true, "summary": "added the marker"}` |
| `idle` | nothing | `{"fixed": false, "summary": "changed nothing"}` |
| `profile` | appends one newline to `unlit.toml` (the TOML stays valid), `git add unlit.toml`, `git commit -m "fix: touch the profile"` | `{"fixed": true, "summary": "touched the profile"}` |
| unset or any other value | writes nothing, prints the reason on stderr | exits 2 |

  The result file's parent folder is created when missing. Exit 0 after the result is written.
- The mode names are exported from the support module as constants; the variable's name too (`FIXER_MODE_ENV`).

### 4.3 The support module (`tests/acceptance/checker_stand_ins.py`)

Reusable by card 06.3.5. It holds the paths of the two scripts and functions, each with a contract docstring:

- `install_claude(bin_dir: Path) -> None`: writes `<bin_dir>/claude` (the fixer, executable) and `<bin_dir>/fake_claude.py`
  (a verbatim copy of `tests/scenario/fake_claude.py`).
- `seed_repository(repo: Path, *, max_fixes: int | None) -> None`: in an existing git repository, writes `check.py` and
  `unlit.toml`, and commits both on the current branch. `unlit.toml` is `version = 1` and, unless `max_fixes` is `None`,
  a `[check]` table with `commands = ["<shlex-quoted sys.executable> check.py"]` and `max_fixes = <max_fixes>`. With
  `None` there is no `[check]` table (the file still exists, so the no-checker test differs from the checked ones only
  by that table).
- The constants `FINDING`, `MARKER = "checked-ok"`, `FIXER_MODE_ENV = "FAKE_FIXER_MODE"`, the three modes, and
  `FOURTEEN`, the tuple of today's phase names in order: `worktree, explore, mark_in_progress, plan_check, spec,
  validate_spec, plan, validate_plan, mark_validated, docs_commit, implement, review, verify, mark_done`.

## 5. The tests (`tests/acceptance/test_checker_loop.py`)

### 5.1 The fixture

Shaped like `test_card_recovery.py`'s `trial` fixture (its lines 58-90), with its own code:

- a temporary `bin/` folder holding the stand-ins (`install_claude`), prepended to `PATH` with `monkeypatch.setenv`;
- a repository `git init -b main`, user name and email configured, `.gitignore` holding `.claude/`, a `README.md`, one
  base commit, then `seed_repository(repo, max_fixes=2)` (the no-checker test seeds with `None`; the fixture takes the
  value by indirect parametrisation or the test calls a factory, at the planner's choice);
- `monkeypatch.chdir(repo)`; `build_app(Settings.from_env({"XDG_DATA_HOME": <tmp>/data}))`; `init`;
- one milestone, one story, one card (`add --title ... --parent ...`);
- a helper that runs `run --card <id> --branch-prefix t --base-branch main --isolation none --verify "git rev-parse
  --verify HEAD" --repo-dir <repo>` through `CliRunner().invoke(app.cli, args, obj=app)` and answers
  `(exit_code, parsed_envelope)`;
- helpers that read, for a run: the phase names in first-appearance order from `unlit events <run_id>` (de-duplicating
  `event["phase"]`, as `tests/scenario/test_bootstrap_card_run.py` line 81 does); and the card's attempt folders under
  `<tmp>/data/unlit/runs/<run_id>/<card_id>/` (`<phase>.<n>`, the rule of `AttemptService`).

`FAKE_FIXER_MODE` is set per test with `monkeypatch.setenv`.

### 5.2 The four tests

| Test | Mode | Observable outcome |
|---|---|---|
| `test_a_finding_is_fixed_in_one_loop_and_the_card_is_done` | `mark` | exit 0, `data.status == "done"`; the phases in order are the first twelve of `FOURTEEN` (through `review`), then `check`, `fix`, `recheck`, then `verify`, `mark_done`; attempt folders `fix.1` exist and `fix.2` does not; `checked-ok` is in the tree of `data.branch` (`git cat-file -e <branch>:checked-ok`) and the commit that added it (`git log <branch> --format=%H -- checked-ok`, non-empty) is an ancestor of `data.branch` |
| `test_a_finding_that_stays_escalates_with_the_finding_in_the_envelope` | `idle` | exit 1, `data.status == "escalated"`, `data.failed_phase == "recheck"`; `data.detail` contains `FINDING`; attempt folders `fix.1`, `fix.2`, `recheck.1`, `recheck.2` exist, `fix.3` does not; `recheck.2/findings.json` exists, is a JSON list, and one of its rows has `message == FINDING`; `verify` is not among the run's phases |
| `test_a_fixer_that_edits_the_profile_escalates_at_fix` | `profile` | exit 1, `data.status == "escalated"`, `data.failed_phase == "fix"`; `data.detail` contains `unlit.toml`; neither `recheck` nor `verify` is among the run's phases |
| `test_a_repository_with_no_checker_runs_the_fourteen_phases` | `mark` (unused) | exit 0, `data.status == "done"`; the run's phases in order equal `FOURTEEN` exactly; no attempt folder named `check.*`, `fix.*` or `recheck.*` |

Every assertion on the envelope passes the envelope as the assertion's message, so a red test shows the run's report.

Tier: acceptance, for all four. Each builds the app with `bootstrap/`, runs one command with its arguments and asserts
the parsed output and the exit code; the further reads (`events`, the data folder, git) observe what that command
wrote in the temporary folder. This is the tier M06 section 10 line 353 assigns, and the only tier that proves the
profile reaches the walk through `runs`, `RunConfig.check` and `bootstrap/workflow_subtask_walker.py`.

Each run is small: one story, one card, the always-passing suite `git rev-parse --verify HEAD`.

## 6. Error paths the tests make visible

- A checker that is broken (no document, or exit 1 with no finding) would escalate at `check`; the stand-in never is,
  so `failed_phase == "check"` in any of the tests above means a stand-in defect, not a pass.
- A fixer stand-in run with no mode exits 2 and writes no result; the run then escalates at `fix` with the harness's
  "no result" detail. No test relies on it; it keeps a forgotten `setenv` loud.
- A phase the fixer hands on that `fake_claude.py` cannot serve escalates as it does in `test_card_recovery.py`.

## 7. Out of scope

- The milestone-run test and any milestone fixture (card 06.3.5), though the stand-ins are built for it.
- `README.md`, `docs/project/engine-deviations.md` (the docs card).
- Any scenario test, recording or replay expectation; any edit under `tests/scenario/`.
- Any change under `unlit/`, unless section 8 applies; any new file or class in `unlit/bootstrap/`.
- A `[check]` table in this repository's `unlit.toml`; anything of `xarch`; the word `xarch` in the new test code.
- `check.protected` entries beyond the implicit `unlit.toml`, a broken-checker acceptance test, a resume test (each is
  pinned in the integration tier, M06 line 350).

## 8. If a test finds a defect

A test that turns red because the code of this milestone is wrong (not because a stand-in is) is kept as written. The
defect is fixed under `unlit/` with a test of its own in the tier that owns that code (`xarch where`), written first and
seen to fail for the right reason. The report says which defect, which test pins it, and that this card's "no file
under `unlit/`" was set aside for it.

## 9. Done when

- The four tests pass; `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- No `#` comment in the new files (the `#!` line is built in a string); each module and public function has a contract
  docstring; no test asserts on the wall clock, reaches a private name, skips or expects failure.
- No file under `tests/scenario/` and no existing test changed.
