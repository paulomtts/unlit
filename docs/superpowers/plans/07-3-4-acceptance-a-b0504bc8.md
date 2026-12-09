# 07.3.4 acceptance: a repository states its flow — design spec

Card `b0504bc8`, story S3 (`2f457abf`), milestone `dc033623` (M07). Blocked by 07.3.8 (`9d40c89e`), which is landed
on this branch (commits `15971e4c`, `6fee5d58`).

**The parent spec** is the revised design, `docs/superpowers/specs/2026-12-08-phase-07-revised-design.md` on the
branch `docs/repository-roles-spec` (commit `041e8e1b`); **the plan** is
`docs/superpowers/plans/2026-12-08-phase-07-revised.md` on the same commit. Line numbers below are of those files at
`041e8e1b`. Read them with `git show 041e8e1b:<path>`.

## 1. What this card delivers

One acceptance file, `tests/acceptance/test_workflow_profile.py`, that drives the app built by `bootstrap/`
(`build_app`) through `unlit run`, `unlit resume`, `unlit status`, `unlit show`, `unlit profile check` and
`unlit workflow show` over a real git repository and a stand-in `claude`, and proves the eleven behaviours of the
card's table (section 5 below). It adds one helper beside it: the **flow stand-in**, an executable script that plays
what the frozen scripted stand-in cannot (section 4).

No production behaviour is added (card text: "Not this card: docs, new production behaviour"). A test of this file
that fails on the landed code is a defect of an earlier card: it is fixed in the code it belongs to, with a test at
that code's tier, not in this file, and the commit message and the report say so (card text; plan line 633).

## 2. Constraints inherited

| Constraint | Source |
|---|---|
| The acceptance tier proves section 1's flow, the quick flow by `--workflow`, a command step that loops back, advice in the comment, `verify = false`, a prompt edited after the run started, a missing prompt, no table at all | parent spec §13, line 428 |
| Section 1's flow: `steps = ["explore", "implement", "security_review"]`, `security_review` with `prompt = ".unlit/prompts/security.md"`, `blocks = true`, `on_fail = "implement"` | parent spec §1, lines 27-35 |
| The bookkeeping (`worktree` first, `mark_in_progress` after `explore`, `docs_commit` only with `spec` or `plan`, `verify` unless `verify = false`, `mark_done` last) is placed by the engine | parent spec §7.1, lines 238-251 |
| A built-in step loses an input whose producer is not before it, in the order of the table; the quick flow's `implement` reads `card`, `parent_story`, `branch`, `base_branch` | parent spec §7.2, lines 259-271 |
| `docs_commit` of a flow with a spec and no plan is `commit_spec`; its `plan_hash` is the spec's hash; the trailer is `Plan-Hash` | parent spec §7.2, lines 283-286; §7.3, lines 291-293; §15 q.9, line 452 |
| An own step answers `{ok, feedback}`; `blocks = true` with `ok` false sends the work to `on_fail` with `feedback`; `blocks = false` never stops | parent spec §4, lines 140-165 |
| A step another step's `on_fail` names always reads `feedback` | parent spec §4, lines 158-159 |
| A command step: `ok` is every command exiting 0, `feedback` the failure's detail; commands split with `shlex`, no shell, run in the worktree, output in the step's logs | parent spec §4, lines 155-158 |
| Advice line `advice (<step>): <feedback>` in the done comment | parent spec §4, lines 160-161; plan 07.3.8, lines 595-599 |
| A prompt is read once, at run start, from the folder of `unlit.toml`; a resume uses the recorded flow and reads no profile | parent spec §5 points 1-3, lines 169-176; plan Review Focus 5, lines 69-70 |
| A missing prompt is the problem `names no file: <path>` under `workflow.<flow>.step.<name>.prompt`, from `unlit profile check` and `unlit run` alike, before any git call | parent spec §5 point 5, lines 179-190 |
| A repository prompt replaces the role's `system.md`; a step with the repository's prompt gets `## Engine notes`, `one_shot` at least | parent spec §5 point 8, lines 194-195; §6, lines 206-215 |
| `verify = false`: a warning on every subtask in the run's report, `verified: nothing (this flow has no verify step)` in the done comment | parent spec §7.3, lines 294-298 |
| `--workflow NAME`; another name is refused with the names there are; a run has one flow, recorded with the run | parent spec §8, lines 307-311 |
| No `[workflow]` table: the digests (`task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`), the stored run row unchanged | parent spec §11, lines 375-378; card rules |
| Nothing under `tests/scenario/` is edited, created or deleted; from it only the path of `fake_claude.py` is used | CLAUDE.md; card text |
| Copy the `trial` fixture's body of `tests/acceptance/test_card_recovery.py`; import nothing from another test file | card text |
| No `#` comments in `tests/`; docstrings state the contract only; no test asserts on the wall clock | CLAUDE.md; plan Global Constraints, lines 42-55 |
| `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run` or `unlit resume` against the real board (every test uses a temporary `XDG_DATA_HOME`) | plan Global Constraints, line 54 |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | CLAUDE.md |

Where the card text, the parent spec and the landed code disagree about a name or a shape, the landed code wins; the
commit message and the report say which (card rules). Facts read in the landed code for this spec:

- The run envelope of a card run (`card_run_service.py:161-173`) carries `run_id`, `branch`, `worktree`, `status`,
  `failed_phase`, `detail` and `warnings`.
- The no-verification warning is `no verification: this flow has no verify step, so no suite ran on <branch>`
  (`walk_service.py:42`).
- An unknown flow is `UnknownFlowError`, message `'<name>' names no flow of the profile; it has: <names joined by ", ">`
  (`runs/domain/errors.py:169-179`). The controller turns it into `RunFlagRefused` (`controller.py:281`), and the CLI
  into a usage error (`typer.BadParameter`, exit code 2, `cli/commands/run.py:212-213`): **there is no JSON envelope**
  on that path, so this test reads the CLI's output text and exit code, not an envelope.
- An invalid profile on `unlit run` is the envelope error type `InvalidProfileError`, exit code 3
  (`controller.py:286`, `engine_fail`); on `unlit profile check` it is `ProfileInvalid` with `problems` as
  `{key, message}` (`cli/commands/profile.py:40-43`).
- The spec commit's subject is `docs: add spec for <card title>` (`docs_commit.py:23`), its trailer a line
  `Plan-Hash: <hash>` (`docs_commit.py:26`).
- `## Engine notes` is the notes heading (`engine_notes.py:7`); the brief's `# phase:`/`# role:` head is in the
  rendered prompt (`prompt.py:207`), so a brief with a repository prompt starts with that prompt's text.
- The run row's `config` dumps without `task_edits` when there is none (`runs/domain/models.py:178-188`); a flow's
  document is `{"name": <flow>, ...}` (`read_profile.py:152`).
- Checkpoint rows carry `workflow` and `digest` per card (`runstore/adapters/db_checkpoints.py:60`).
- An attempt's folder is `<data_dir>/runs/<run_id>/<card_id>/<phase>.<n>/`, its brief `prompt.txt` (the brief path of
  this very task; `test_checker_loop.py:114-120`). A command step's output goes to the step's logs, as `verify`'s go
  to `stdout.log` and `stderr.log` (`local_suite_logs.py:5-9`); the planner confirms the folder the landed
  `run_commands` writes them to before pinning a file name.

## 3. Files

| Path | Role | `xarch where` |
|---|---|---|
| `tests/acceptance/test_workflow_profile.py` (new) | the eleven tests, a copy of the `Trial` dataclass and `trial` fixture body, the profile texts | acceptance; test code from `tests/acceptance/` only (checked) |
| `tests/acceptance/fake_flow_agent.py` (new) | the flow stand-in's source, installed as the executable `claude` (section 4) | acceptance, test code from `tests/acceptance/` only (checked for a sibling helper path) |

No other file changes, unless a test exposes an earlier card's defect (section 1).

The test file uses only the **path** of `tests/scenario/fake_claude.py` (copied verbatim into the stand-in's `bin`
folder) and only the **path** of `fake_flow_agent.py` (copied as `bin/claude`); it imports neither. It imports nothing
from `test_card_recovery.py`, `test_checker_loop.py` or `checker_stand_ins.py`: what it needs of them is copied.

## 4. The flow stand-in

The frozen scripted stand-in cannot play most of these flows (explore findings): it has no behaviour for an own step
(`fake_claude.py:960`, `raise FakeClaudeError("no behaviour for phase …")`), and its `implement` and `review` raise on
a brief with no `## plan_path` or no `## plan_hash` (`fake_claude.py:715-721`, `:897-898`, `:921-924`). The flow
stand-in follows `tests/acceptance/fake_fixer.py`: a stdlib-only script, run under `#!<python>`, installed as
`<bin>/claude` beside a verbatim copy `<bin>/fake_claude.py`.

Its contract:

1. It reads the brief named by the `-p` sentence, the phase from the `# phase:` head, the result path and the JSON
   schema from `## Result contract`, and the `## <name>` sections, exactly as the scripted stand-in does.
2. **An own step** (a phase that is none of `explore`, `spec`, `validate_spec`, `plan`, `validate_plan`, `implement`,
   `review`, `fix`, `resolve`) answers from the JSON file `fake-flow-answers` in the repository's git common dir (found
   with `git rev-parse --git-common-dir` from its working folder, so it is in no worktree's tree). The file is an
   object from step name to a list of `{"ok": bool, "feedback": str}`. The stand-in takes the first entry of its
   step's list, writes the file back without it, and answers that entry; with no file, no list or an empty list it
   answers `{"ok": true, "feedback": ""}`. It changes no file of the worktree.
3. **`implement` whose brief lacks `## plan_path` or `## plan_hash`** writes `IMPLEMENTATION.md` in its working folder
   (a text naming the card), stages everything, and when the tree changed commits it with the message
   `feat: implement this card`, followed by a blank line and `Plan-Hash: <value of ## plan_hash>` when the brief has
   that section. It answers `blocked` false, `blocked_reason` null, `resumed` true exactly when nothing changed,
   `plan_hash` the section's value or `""`, `report` a fixed text.
4. **`review` whose brief lacks `## plan_path` or `## plan_hash`** reports what git says in its working folder:
   `porcelain` from `git status --porcelain`, `commit_count` the commits of `<## base_branch>..HEAD`, `tagged_count`
   those whose message holds `Plan-Hash: <value of ## plan_hash>` (0 with no such section), `plan_hash` the section's
   value or `""`, `findings` and `unresolved_blockers` empty, `fix_summary` a fixed text. When the file
   `fake-claude-review-fail` in the git common dir (the scripted stand-in's `REVIEW_FAIL_MARKER`, one branch per line)
   names the brief's `## branch`, it reports instead a non-empty `porcelain` (a line such as
   `?? fake-flow: the review-fail marker names this branch`), so the `review_commits` gate blocks the card. Without
   this, a quick-flow review (no `## plan_path`) could never be failed by the marker (section 5.3, point 2).
5. **Every other launch** replaces itself with `<python> <bin>/fake_claude.py` and its own arguments, working folder
   and environment, so the scripted stand-in plays it with all its switches (`REVIEW_FAIL_MARKER` included).
6. The answer's keys are the schema's (the review schema's `commitCount` and `taggedCount` are aliases): the stand-in
   fills the schema's skeleton and overrides the fields above, as the scripted stand-in does. It may load the copy
   `<bin>/fake_claude.py` at run time to reuse its brief parsing and skeleton (`sections`, `schema_of`,
   `payload_from_schema`, `override`, `result_path_of`, `git`), which is not an import from `tests/scenario/`; or
   replicate them. The plan decides.
7. A brief it cannot read (no `-p` sentence, no head, no result path) exits non-zero with a message on stderr, writing
   nothing.

The stand-in is test code: its docstrings state this contract, and it holds no `#` comment.

## 5. The tests

All are **acceptance** tier: each builds the app with `build_app(Settings.from_env({"XDG_DATA_HOME": ...}))`, runs
commands through `app.cli` with `CliRunner`, and asserts the exit code and the parsed envelope or output, plus what
the run leaves on disk and in git (the tier's litmus, `xarch where`). They are acceptance and not integration because
what they prove is the wiring the parent spec's §13 assigns to this tier: profile → settings → run row → composed
flow → walk → board comment, end to end; each part already has its unit or integration test in the cards before.

### 5.1 The bench

A copy of the `trial` fixture's body (`test_card_recovery.py:66-96`), changed only in what this file needs:

- `bin/claude` is `fake_flow_agent.py` behind `#!<sys.executable>`, mode 0755; `bin/fake_claude.py` is a verbatim
  copy of `tests/scenario/fake_claude.py`; `bin` is first on `PATH`.
- The repository is `git init -b main` with `user.email`/`user.name`, `.gitignore` (`.claude/`) and `README.md`
  committed as `base`; the working directory is the repository.
- One card is enough: Milestone > Story > Card (`A`). The board is created with `init` and `add`.
- A `seed(profile, files)` step writes `unlit.toml` and each `{path: text}` (the prompt files, `build.py`) into the
  repository and commits them on `main` **before** the run (card text).
- `run_card(*extra, verify=True)`: `unlit run --card <A> --branch-prefix t --base-branch main --isolation none
  --repo-dir <repo>` with `--verify 'test -f <gate>'` unless `verify` is false, then `extra`; the gate file is
  touched by the bench so a suite passes.
- Readers: `status(run_id)` (the subtask's phase names from `unlit status <run> --repo-dir <repo>`),
  `attempts(run_id)` (attempt folder names), `brief(run_id, attempt)` (the attempt's `prompt.txt`),
  `comments()` (`unlit show <A>`), `refs()` (`git for-each-ref`), `run_rows()` and `config(run_id)` (read
  `<data_dir>/runs.db` with `sqlite3`: the `runs` rows, and the parsed `config` of one), `answers(table)` (writes
  `fake-flow-answers` in `<repo>/.git`).

### 5.2 The table

The profile texts start `version = 1`. "Done" means exit code 0 and `data.status == "done"`.

| # | Test | Given | Then |
|---|---|---|---|
| 1 | `test_the_owners_flow_runs_to_done` | §1's profile; `.unlit/prompts/security.md` holding a known first line | done; the phases are exactly `worktree, explore, mark_in_progress, implement, security_review, verify, mark_done`; `security_review.1/prompt.txt` starts with the text of `security.md` and holds `## Engine notes` |
| 2 | `test_a_blocking_step_sends_the_coder_back` | the same; `fake-flow-answers` gives `security_review` one `{ok: false, feedback: F}` | done; attempt folders `implement.1`, `implement.2`, `security_review.1`, `security_review.2`; the brief of `implement.2` holds F and that of `implement.1` does not |
| 3 | `test_the_quick_flow_is_chosen_by_the_flag` | `[workflow.quick] remove = ["spec", "validate_spec", "plan", "validate_plan"]`; `run_card("--workflow", "quick")` | done; the phases are exactly `worktree, explore, mark_in_progress, implement, review, verify, mark_done`; `implement.1/prompt.txt` holds `## card` and no `## plan_path`; `config(run)["task_edits"]["name"] == "quick"` |
| 4 | `test_a_command_step_fails_once_and_loops_back` | `[workflow.task.step.build]` with `after = "implement"`, `run = ["<python> build.py <tmp>/built-once"]`, `on_fail = "implement"`; `build.py` committed: when its argument's file is missing it creates it, prints a known line and exits 1, else prints `build ok` and exits 0 | done; `build` stands directly after `implement` in the phases; attempt folders `implement.1`, `implement.2`, `build.1`, `build.2`; a log of `build.1` holds the known line; the brief of `implement.2` holds it too (the `feedback` of §4) |
| 5 | `test_a_spec_without_a_plan_lands_on_the_branch` | `[workflow.task] steps = ["explore", "spec", "implement", "review"]` | done; the phases are exactly `worktree, explore, mark_in_progress, spec, docs_commit, implement, review, verify, mark_done`; on `main..<branch>` one commit's subject starts `docs: add spec for `, and its `Plan-Hash: H` line names the hash every other commit of that range carries; `git status --porcelain` in `data.worktree` is empty |
| 6 | `test_advice_reaches_the_card` | `[workflow.task.step.changelog]` with `after = "review"`, `prompt = ".unlit/prompts/changelog.md"`, `blocks = false`; answers give `changelog` `{ok: false, feedback: "add a line to CHANGELOG.md"}` | done; the last comment of the card holds `advice (changelog): add a line to CHANGELOG.md` |
| 7 | `test_a_flow_without_verify_says_so` | `[workflow.task] verify = false`; `run_card(verify=False)` (no `--verify` flag) | done; no `verify` in the phases; `data.warnings` holds `no verification: this flow has no verify step, so no suite ran on <data.branch>`; the last comment holds `verified: nothing (this flow has no verify step)` |
| 8 | `test_a_prompt_edited_after_the_run_started_does_not_change_its_resume` | `[workflow.task.step.review] prompt = ".unlit/prompts/review.md"` holding text T1; the scripted stand-in's `REVIEW_FAIL_MARKER` (`<repo>/.git/fake-claude-review-fail`) names the card's branch | the run exits 1, `escalated`, `failed_phase` `review`; then the marker is removed and `review.md` in the repository's checkout is rewritten to T2 (not committed); `unlit resume <run> --repo-dir <repo>` is done with the same `run_id`; the review attempt folder the resume made starts with T1 and holds no line of T2 |
| 9 | `test_a_missing_prompt_refuses_the_run_and_the_check_alike` | §1's profile with `prompt = ".unlit/prompts/missing.md"` and no such file | `unlit run` exits 3 with error type `InvalidProfileError`, its message holding `workflow.task.step.security_review.prompt: names no file: .unlit/prompts/missing.md`; `unlit profile check` gives `ProfileInvalid` with a problem `{key: "workflow.task.step.security_review.prompt", message: "names no file: .unlit/prompts/missing.md"}`; `run_rows()` is empty and `refs()` is unchanged |
| 10 | `test_an_unknown_workflow_is_refused` | `[workflow.quick]` as in 3; `run_card("--workflow", "nope")` invoked raw (no envelope on this path, section 2) | exit code 2; the output holds `--workflow` and `'nope' names no flow of the profile; it has: ` followed by a list that holds `quick`; `run_rows()` is empty and `refs()` is unchanged |
| 11 | `test_a_repository_with_no_workflow_table_runs_the_fourteen_phases` | `unlit.toml` is `version = 1` only | done; the phases are exactly the fourteen (`worktree, explore, mark_in_progress, plan_check, spec, validate_spec, plan, validate_plan, mark_validated, docs_commit, implement, review, verify, mark_done`); `unlit workflow show --path <repo>` gives `data.digest == "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"`; every checkpoint row of the run for workflow `task` holds that digest; `"task_edits" not in config(run)` |

Notes on the table:

- Test 1's profile has no `review`, so it has no `docs_commit` (no `spec`, no `plan`); `implement` and its loop are
  played by the flow stand-in (section 4, point 3), `security_review` by point 2.
- Tests 4, 6, 8 and 11 keep the built-in steps, so their `implement` and `review` briefs carry `## plan_path` and
  `## plan_hash` and the scripted stand-in plays them. In test 4 the second `implement` changes nothing and answers
  `resumed`, which the built-in `implement_blocked` gate accepts; the build passes because `built-once` now exists.
- Test 4's marker lives under `tmp_path`, outside the repository, so no worktree is dirtied and `review` is not
  affected.
- Test 5's `implement` and `review` are played by the flow stand-in (their briefs carry `## spec_path` in place of
  `## plan_path`); the stand-in's `implement` tags its commit with the brief's `## plan_hash`, which is the spec's
  hash, and its `review` counts the tagged commits, so the `review` and `plan_hash` gates judge real git.
- Test 8 proves Review Focus 5 (plan lines 69-70): the review prompt is read once at run start; the rewrite in the
  checkout the profile is read from reaches no resumed brief. The `review` phase has no retry and no `on_fail`
  (`bundled_workflows.py:76-82`), so one failing review escalates the card; a resume runs it again.
- Test 9 holds `run_rows()` empty and refs unchanged: the parent spec's "before any git call" (§5 point 5).
- Test 10: the card names `RunFlagRefused`; at the acceptance tier that answer is the CLI's usage error. The
  controller's `RunFlagRefused` itself is pinned in `tests/modules/runs/` and `tests/cli/commands/test_run.py:445`.
- Test 11 pins the `task` digest only: a card run walks no `integrate`, so the `integrate` digest
  (`cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1`) has no surface at this tier; it stays pinned
  where 07.1.3 pins it.

### 5.3 Inputs a person will meet that the table does not exercise

Each of these is exercised below, in the test that owns the code path; the plan carries them into its tasks.

1. **An own step whose answer the stand-in gives `ok: true` with a non-blank feedback, and `blocks = true`.** Expected:
   the card goes on, and the feedback still reaches the comment as advice. Added to test 1: the answers give
   `security_review` `{ok: true, feedback: "consider a timeout"}`; the last comment holds
   `advice (security_review): consider a timeout`.
2. **A resume of a quick-flow run keeps the flow** (parent spec §8, line 309: "a resume keeps it"). Expected: the
   escalated card's comment names `unlit resume <run>` (`test_card_recovery.py:131`), and the resumed walk is the
   quick flow. Added to test 3 as a second half on a second card or a fresh bench: a quick-flow run with
   `REVIEW_FAIL_MARKER` naming the branch escalates at `review`; the marker is removed; `unlit resume` is done; the
   resumed walk's phases are the seven and `config(run)["task_edits"]["name"]` is still `quick`.
3. **A blocking own step that answers `ok: false` more times than the loop allows.** Expected: the card escalates at
   that step with its feedback as the detail, not a crash and not `done`. Added to test 2 as a second run on a fresh
   bench: the answers give `security_review` two `{ok: false, feedback: F}` (with `max_loops` 1 by default); the run
   exits 1, `escalated`, `failed_phase` `security_review`, `detail` holding F.
4. **`verify = false` with no `--verify` and no `--allow-no-verification`.** Expected: the run starts and is done; it
   is not refused for a missing suite. That is test 7's given; the test asserts exit code 0 before anything else.
5. **The worktree left after a flow with no `review`.** Expected: clean, since the stand-in commits everything.
   Added to test 1: `git status --porcelain` in `data.worktree` is empty.

## 6. Error paths

| Path | Observable |
|---|---|
| missing prompt file | test 9: `InvalidProfileError` exit 3 / `ProfileInvalid`, the same `{key, message}`; no run row, no ref |
| unknown flow | test 10: usage error, exit 2, the flows named; no run row, no ref |
| a blocking own step says no | test 2: the work loops to `implement` with the feedback, then done |
| a command step fails | test 4: the work loops to `implement` with the command's output, then done |
| a review fails, then a resume | test 8: escalated, then done on resume with the recorded prompt |
| an advisory own step says no | test 6: done, advice in the comment |

## 7. Out of scope

- Docs: `docs/project/engine-deviations.md`, the profile docs, `docs/roadmap.html` (card 07.3.5; parent spec §16).
- New production behaviour of any kind (card text). A failing test leads to a fix in an earlier card's code with a
  test at that tier, reported as such, not to a change in this file.
- Anything under `tests/scenario/` (frozen); a recording; a scenario test (parent spec §13, line 429: "No scenario
  test and no recording").
- `unlit workflow show` beyond the one digest read in test 11 (covered by `tests/acceptance/test_workflow_show.py`,
  card 07.3.7).
- The done comment's composition rules (unit-tested in 07.3.8), the flow's composition rules (07.1.5 to 07.1.12), the
  prompt file's refusals other than "names no file" (07.2.5), the relaunch command's rendering (07.3.6).
- A checker (`[check]`) in these flows: covered by `test_checker_loop.py`.
- Section 14 of the parent spec (a flow per card in one run, `integrate`'s prompt, an own answer shape, tool lists,
  parallel steps) and section 16 (phases 08, 09, moving out of `bootstrap/`).
- A `[workflow]` table in this repository's own `unlit.toml` (parent spec §15 q.13).

## 8. Hand-off to the planner

- One task builds the bench and the flow stand-in with tests 1 and 11 (the stand-in's own-step and short-`implement`
  paths, and the unchanged default); later tasks add tests in the table's order, each with the inputs of 5.3 that
  belong to it. Each task runs its new test red only where it exposes a defect; a test that passes on the landed code
  is the expected outcome for a pure acceptance card, and the plan says so instead of inventing a failing step.
- Before writing test 4, read the landed `run_commands` service to name the log file the step's output goes to.
- Before writing test 11, read `runstore/adapters/db_checkpoints.py` for the checkpoint table's name and database file.
- Every run of the suite: `export TMPDIR=/home/mtts/.cache/ur-tmp`; stop a stuck test with `timeout`, never `pkill`.
- Commit message: `acceptance: a repository states its flow`, with the `Plan-Hash` trailer the workflow gives the
  plan, and a note of every earlier card's defect fixed on the way.

---

# 07.3.4 acceptance: a repository states its flow — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One acceptance file, `tests/acceptance/test_workflow_profile.py`, and its flow stand-in,
`tests/acceptance/fake_flow_agent.py`, that prove through `unlit run`/`resume`/`status`/`show`/`profile check`/
`workflow show` that a repository's `[workflow]` table in `unlit.toml` drives a card run end to end.

**Architecture:** Each test builds the app with `build_app(Settings.from_env({"XDG_DATA_HOME": ...}))` over a real
git repository in `tmp_path`, puts a stand-in `claude` first on `PATH`, seeds `unlit.toml` and its prompt files on
`main`, runs the CLI through `CliRunner`, and asserts the exit code, the envelope, the attempt folders, the briefs, the
board comment, git and the run database. The flow stand-in plays what the frozen scripted stand-in
(`tests/scenario/fake_claude.py`) cannot (an own step, a planless `implement` or `review`) and hands every other launch
to a verbatim copy of it.

**Tech Stack:** Python 3, pytest, typer's `CliRunner`, git, sqlite3 (stdlib), `uv`.

**Spec:** `docs/superpowers/specs/07-3-4-acceptance-a-b0504bc8.md` (prepended above, verbatim, before this plan).

## Global Constraints

- No production behaviour is added. A test that fails on the landed code is a defect of an earlier card: fix it in the
  code it belongs to, with a test at that code's tier, and say so in the commit message and the report.
- Nothing under `tests/scenario/` is edited, created or deleted; of it only the **path** of `fake_claude.py` is used.
- Import nothing from another test file (`test_card_recovery.py`, `test_checker_loop.py`, `checker_stand_ins.py`):
  what is needed is copied.
- No `#` comments in `tests/` (tool directives such as `# noqa` excepted); docstrings state the contract only.
- No test asserts on the wall clock.
- Before every test run: `export TMPDIR=/home/mtts/.cache/ur-tmp`. Never run `unlit run` or `unlit resume` against the
  real board: every test uses a temporary `XDG_DATA_HOME`.
- Stop a stuck test with `timeout` (every pytest command below carries one), never `pkill`/`killall`.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Where the card text, the parent spec and the landed code disagree on a name or a shape, the landed code wins; the
  commit message and the report say which.

## What the planner verified on the landed code

The planner prototyped the whole file and the stand-in exactly as written below, ran them, then removed them. On the
landed branch (`6fee5d58`) all thirteen tests pass, `uv run ruff check` and `uv run xarch check --strict` are clean
and the full `uv run pytest -q` passed (15879 tests). So **no task has a RED step that fails on production code**: as the
spec's hand-off says, a test passing on the landed code is the expected outcome of an acceptance card. The only RED
step is Task 1's, where the stand-in does not exist yet. If a test does fail for you, stop and diagnose it with
superpowers:systematic-debugging before touching anything: it is either an earlier card's defect (fix it there, with a
test at its tier) or a transcription error in this file.

Facts the planner read in the landed code and pinned below, where they differ from or sharpen the spec:

1. **Unknown `--workflow` (test 10).** The CLI never reaches `UnknownFlowError`'s message: `RunFlagsService`
   (`unlit/modules/runs/application/services/run_flags_service.py:94-98`) turns it into a `RunFlagError` whose text
   is `names no workflow of <root>/unlit.toml; it has: <flows, sorted, joined by ", ">`, which typer prints as
   `Invalid value for '--workflow': names no workflow of <repo>/unlit.toml; it has: quick` in a Rich box, exit code 2.
   The test asserts that text (landed code wins over the spec's `'nope' names no flow of the profile; it has: `). The
   box is flattened (`│` removed, whitespace collapsed) and `COLUMNS=1000` stops Rich from wrapping a long path.
   Note for the report: the refusal does not echo the name asked for (`nope`); that is a possible follow-up for the
   card that owns `run_flags_service.py`, not a change for this card.
2. **A command step's output (test 4)** goes to `<attempt folder>/stdout.log` and `stderr.log`
   (`unlit/modules/workflow/adapters/local_suite_logs.py:5-9`): `VerifyService.run_commands` calls `run_suite` with
   the `log_dir` the step runner makes for `<phase>.<n>` (`step_runner.py:44-47`). The failed build's `feedback` is
   `verification failed: <command> — exit 1 — <last line>` and reaches `implement.2`'s brief.
3. **The checkpoint table (test 11)** is `checkpoints` in `<data_dir>/runs.db`, columns `run_id`, `card_id`, `seq`,
   `workflow`, `digest`, … (`unlit/modules/runstore/adapters/db_checkpoints.py:58`).
4. **`## plan_path` appears in prose** in a quick-flow `implement` brief's `## Engine notes` (``no `## plan_path`
   section``), so a brief is searched for the heading **line** `"\n## plan_path\n"`, never the bare text.
5. **A blocking own step's default loop** is one: two `ok: false` answers escalate at the step with its feedback in
   `detail`; one loops back and then passes.
6. **`unlit profile check` on an invalid profile** exits 1 with `ProfileInvalid`; `unlit run` exits 3 with
   `InvalidProfileError` and the message `<path> is not a valid profile: <key>: <message>`.
7. **The resumed review (test 8)** makes `review.2`; the test finds the review attempt the resume made as the set
   difference of attempt folders before and after the resume, so it does not hard-code the number.
8. **The stand-in reuses the scripted stand-in** by loading the copy `<bin>/fake_claude.py` at run time with
   `importlib` (spec §4 point 6 leaves the choice to the plan): `prompt_path_from_argv`, `phase_of`, `result_path_of`,
   `schema_of`, `payload_from_schema`, `sections`, `override`, `_section`, `_common_dir_file`, `review_fail_branches`,
   `git`, `IMPLEMENTATION_NAME`, `FakeClaudeError`. This is no import from `tests/scenario/`: it loads the copy in
   `bin`. The review schema's property names are `commit_count`/`tagged_count` (aliases accept both), and `override`
   refuses a name the schema lacks, so drift is caught.

## Review Focus

1. **An own step answering `ok: true` with non-blank feedback on a blocking step** — the card goes on and the feedback
   still reaches the done comment as `advice (<step>): …`. Pinned in Task 1 (`test_the_owners_flow_runs_to_done`).
2. **A resume of a quick-flow run** — the resumed walk is still the quick flow and `task_edits.name` is still `quick`.
   Pinned in Task 3 (`test_a_resumed_quick_flow_run_keeps_its_flow`).
3. **A blocking own step that says no more times than the loop allows** — escalated at that step with its feedback
   as the detail, not a crash and not `done`. Pinned in Task 2
   (`test_a_blocking_step_that_keeps_saying_no_escalates_with_its_feedback`).
4. **`verify = false` with no `--verify` and no `--allow-no-verification`** — the run starts and is done, not
   refused for a missing suite. Pinned in Task 6 (`test_a_flow_without_verify_says_so` asserts exit 0 first, through
   `done`).
5. **The worktree a flow with no `review` leaves** — clean. Pinned in Task 1 (`git status --porcelain` in
   `data.worktree` is empty).

---

## File Structure

| Path | Responsibility |
|---|---|
| `tests/acceptance/fake_flow_agent.py` (create) | The flow stand-in: installed as `<bin>/claude`; plays own steps from `fake-flow-answers`, planless `implement`/`review` from git; hands every other launch to `<bin>/fake_claude.py`. |
| `tests/acceptance/test_workflow_profile.py` (create) | The bench (`Trial` and `trial`, a copy of `test_card_recovery.py`'s fixture adapted to one card and the flow stand-in) and the thirteen tests. |

No other file changes.

---

### Task 1: The flow stand-in, the bench, section 1's flow and the unchanged default

**Files:**
- Create: `tests/acceptance/fake_flow_agent.py`
- Create: `tests/acceptance/test_workflow_profile.py`

**Interfaces:**
- Consumes: `unlit.bootstrap.app.App`, `build_app`; `unlit.bootstrap.settings.Settings.from_env`; the path of
  `tests/scenario/fake_claude.py`.
- Produces (used by every later task, all in `test_workflow_profile.py`):
  - constants `PREFIX = "t"`, `TASK_DIGEST`, `FOURTEEN: list[str]`, `SECURITY_PROMPT: str`, `OWNERS_FLOW: str`
    (a `str.format` template with `{prompt}`);
  - `git(repo: Path, *args: str) -> str`;
  - `Trial` with `app`, `repo`, `card: str`, `gate: Path` and the methods `invoke(*args) -> tuple[int, dict]`,
    `seed(profile: str, files: dict[str, str] | None = None) -> None`,
    `run_args(*extra: str, verify: bool = True) -> list[str]`, `run_card(*extra: str, verify: bool = True)
    -> tuple[int, dict]`, `resume(run_id: str) -> tuple[int, dict]`, `status(run_id: str) -> list[str]`,
    `folder(run_id: str) -> Path`, `attempts(run_id: str) -> set[str]`, `brief(run_id: str, attempt: str) -> str`,
    `comments() -> list[str]`, `refs() -> str`, `run_rows() -> list[tuple[str, str]]`, `config(run_id: str) -> dict`,
    `checkpoints(run_id: str, workflow: str) -> list[str]`, `answers(table: dict[str, list[dict[str, object]]])
    -> None`, `fail_review(branch: str) -> None`, `pass_review() -> None`;
  - the fixture `trial(tmp_path, monkeypatch) -> Trial` (gate already touched, so a suite passes);
  - `done(code: int, envelope: dict) -> str` (the run id), `escalated_at(code: int, envelope: dict, phase: str) -> str`,
    `owners_flow(trial: Trial, prompt: str = ".unlit/prompts/security.md") -> None`, `branch_of(trial: Trial) -> str`.
  - The stand-in's contract (spec §4): own-step answers from `<git common dir>/fake-flow-answers`, a JSON object of
    step name to a list of `{"ok": bool, "feedback": str}`, first entry consumed first.

- [ ] **Step 1: Write the test file with the bench and the first two tests**

Create `tests/acceptance/test_workflow_profile.py` with exactly this content:

```python
"""A repository states its flow in `unlit.toml`: a card run walks the steps the flow names, with the repository's own
prompts and commands, loops back where a blocking step says no, puts advice in the done comment, says so when it has no
verification, keeps the flow and the prompts it started with across a resume, and refuses a prompt that names no file
or a flow the profile does not hold before any git call. With no `[workflow]` table it walks the fourteen phases."""

import json
import os
import shlex
import shutil
import sqlite3
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings

STAND_IN = Path(__file__).parents[1] / "scenario" / "fake_claude.py"
"""The scripted stand-in for `claude`, copied verbatim beside the flow stand-in."""

FLOW_STAND_IN = Path(__file__).with_name("fake_flow_agent.py")
"""The flow stand-in, installed as `claude`."""

PREFIX = "t"

TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
"""The digest of the built-in `task` workflow."""

FOURTEEN = [
    "worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
    "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done",
]
"""The phases of a card run over a repository with no `[workflow]` table."""

SECURITY_PROMPT = "You are the security reviewer of this repository; read the diff and say whether it is safe.\n"
"""The text of `.unlit/prompts/security.md`."""

OWNERS_FLOW = (
    'version = 1\n\n[workflow.task]\nsteps = ["explore", "implement", "security_review"]\n\n'
    '[workflow.task.step.security_review]\nprompt = "{prompt}"\nblocks = true\non_fail = "implement"\n'
)
"""Section 1's flow, the security step's prompt left to fill."""


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


@dataclass
class Trial:
    app: App
    repo: Path
    card: str
    gate: Path

    def invoke(self, *args: str) -> tuple[int, dict]:
        result = CliRunner().invoke(self.app.cli, list(args), obj=self.app)
        return result.exit_code, json.loads(result.stdout)

    def seed(self, profile: str, files: dict[str, str] | None = None) -> None:
        """Write `unlit.toml` and each `{path: text}` into the repository and commit them on `main`."""
        (self.repo / "unlit.toml").write_text(profile, encoding="utf-8")
        for relative, text in (files or {}).items():
            path = self.repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "seed the profile")

    def run_args(self, *extra: str, verify: bool = True) -> list[str]:
        suite = ["--verify", f"test -f {shlex.quote(str(self.gate))}"] if verify else []
        return [
            "run", "--card", self.card, "--branch-prefix", PREFIX, "--base-branch", "main", "--isolation", "none",
            *suite, "--repo-dir", str(self.repo), *extra,
        ]

    def run_card(self, *extra: str, verify: bool = True) -> tuple[int, dict]:
        return self.invoke(*self.run_args(*extra, verify=verify))

    def resume(self, run_id: str) -> tuple[int, dict]:
        return self.invoke("resume", run_id, "--repo-dir", str(self.repo))

    def status(self, run_id: str) -> list[str]:
        """The card's phase names, as `unlit status` shows them."""
        data = self.invoke("status", run_id, "--repo-dir", str(self.repo))[1]["data"]
        return [phase["name"] for story in data["stories"] for each in story["subtasks"] for phase in each["phases"]]

    def folder(self, run_id: str) -> Path:
        return self.app.settings.data_dir / "runs" / run_id / self.card

    def attempts(self, run_id: str) -> set[str]:
        return {entry.name for entry in self.folder(run_id).iterdir() if entry.is_dir()}

    def brief(self, run_id: str, attempt: str) -> str:
        return (self.folder(run_id) / attempt / "prompt.txt").read_text(encoding="utf-8")

    def comments(self) -> list[str]:
        return [each["body"] for each in self.invoke("show", self.card)[1]["data"]["comments"]]

    def refs(self) -> str:
        return git(self.repo, "for-each-ref", "--format=%(refname) %(objectname)")

    def run_rows(self) -> list[tuple[str, str]]:
        database = self.app.settings.data_dir / "runs.db"
        if not database.exists():
            return []
        with sqlite3.connect(database) as db:
            return db.execute("SELECT id, config FROM runs").fetchall()

    def config(self, run_id: str) -> dict:
        return json.loads(dict(self.run_rows())[run_id])

    def checkpoints(self, run_id: str, workflow: str) -> list[str]:
        with sqlite3.connect(self.app.settings.data_dir / "runs.db") as db:
            rows = db.execute("SELECT digest FROM checkpoints WHERE run_id = ? AND workflow = ?", (run_id, workflow))
            return [digest for (digest,) in rows.fetchall()]

    def answers(self, table: dict[str, list[dict[str, object]]]) -> None:
        (self.repo / ".git" / "fake-flow-answers").write_text(json.dumps(table), encoding="utf-8")

    def fail_review(self, branch: str) -> None:
        (self.repo / ".git" / "fake-claude-review-fail").write_text(branch + "\n", encoding="utf-8")

    def pass_review(self) -> None:
        (self.repo / ".git" / "fake-claude-review-fail").unlink()


@pytest.fixture
def trial(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Trial:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    claude = bin_dir / "claude"
    claude.write_text(f"#!{sys.executable}\n" + FLOW_STAND_IN.read_text(encoding="utf-8"), encoding="utf-8")
    claude.chmod(0o755)
    shutil.copyfile(STAND_IN, bin_dir / "fake_claude.py")
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    (repo / ".gitignore").write_text(".claude/\n", encoding="utf-8")
    (repo / "README.md").write_text("base\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "base")
    monkeypatch.chdir(repo)
    app = build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}))
    assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0
    trial = Trial(app, repo, "", tmp_path / "gate-ok")
    milestone = trial.invoke("add", "--title", "Milestone")[1]["data"]["id"]
    story = trial.invoke("add", "--title", "Story", "--parent", milestone)[1]["data"]["id"]
    trial.card = trial.invoke("add", "--title", "A", "--parent", story)[1]["data"]["id"]
    trial.gate.touch()
    return trial


def done(code: int, envelope: dict) -> str:
    """The run id of a card run that is done; an `AssertionError` naming the envelope when it is not."""
    assert (code, envelope.get("data", {}).get("status")) == (0, "done"), envelope
    return envelope["data"]["run_id"]


def escalated_at(code: int, envelope: dict, phase: str) -> str:
    """The run id of a card run escalated at `phase`; an `AssertionError` naming the envelope when it is not."""
    assert (code, envelope["data"]["status"], envelope["data"]["failed_phase"]) == (1, "escalated", phase), envelope
    return envelope["data"]["run_id"]


def owners_flow(trial: Trial, prompt: str = ".unlit/prompts/security.md") -> None:
    """Seed section 1's flow, its security step's prompt `prompt`, with `.unlit/prompts/security.md` committed."""
    trial.seed(OWNERS_FLOW.format(prompt=prompt), {".unlit/prompts/security.md": SECURITY_PROMPT})


def branch_of(trial: Trial) -> str:
    """The branch a card run of the bench's card works on."""
    return f"{PREFIX}/task-a-{trial.card[:8]}"


def test_the_owners_flow_runs_to_done(trial: Trial) -> None:
    owners_flow(trial)
    trial.answers({"security_review": [{"ok": True, "feedback": "consider a timeout"}]})

    code, envelope = trial.run_card()

    run_id = done(code, envelope)
    assert trial.status(run_id) == [
        "worktree", "explore", "mark_in_progress", "implement", "security_review", "verify", "mark_done",
    ]
    brief = trial.brief(run_id, "security_review.1")
    assert (brief.startswith(SECURITY_PROMPT), "\n## Engine notes\n" in brief) == (True, True), brief
    assert "advice (security_review): consider a timeout" in trial.comments()[-1]
    assert git(Path(envelope["data"]["worktree"]), "status", "--porcelain") == ""


def test_a_repository_with_no_workflow_table_runs_the_fourteen_phases(trial: Trial) -> None:
    trial.seed("version = 1\n")

    code, envelope = trial.run_card()

    run_id = done(code, envelope)
    assert trial.status(run_id) == FOURTEEN
    assert trial.invoke("workflow", "show", "--path", str(trial.repo))[1]["data"]["digest"] == TASK_DIGEST
    assert trial.checkpoints(run_id, "task") and set(trial.checkpoints(run_id, "task")) == {TASK_DIGEST}
    assert "task_edits" not in trial.config(run_id)
```

- [ ] **Step 2: Run the tests to see them fail for the missing stand-in**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/acceptance/test_workflow_profile.py
```
Expected: 2 errors at setup, `FileNotFoundError: ... tests/acceptance/fake_flow_agent.py` (the fixture reads
`FLOW_STAND_IN`).

- [ ] **Step 3: Write the flow stand-in**

Create `tests/acceptance/fake_flow_agent.py` with exactly this content (no `#` comment anywhere; it is test code):

```python
"""A stand-in for the `claude` executable that plays what the scripted stand-in cannot: a repository's own step, and an
`implement` or a `review` whose brief names no plan.

Installed as `<bin>/claude` behind `#!<python>`, beside a verbatim copy of the scripted stand-in, `<bin>/fake_claude.py`,
whose brief parsing and schema skeleton it loads from that copy at run time. It reads the brief named by the `-p`
sentence, the phase from its `# phase:` head and the result path and schema from its `## Result contract`.

An own step (a phase that is none of `BUILT_IN`) answers the first entry of its list in the JSON file `ANSWERS` of the
repository's git common dir, an object from step name to a list of `{"ok", "feedback"}`, and writes the file back
without it; with no file, no list or an empty list it answers `{"ok": true, "feedback": ""}`. It changes no file of the
worktree.

An `implement` whose brief lacks `## plan_path` or `## plan_hash` writes `IMPLEMENTATION.md` naming the card, stages
everything and, when the tree changed, commits it as `feat: implement this card`, with the trailer
`Plan-Hash: <## plan_hash>` when the brief has that section; it answers `resumed` exactly when nothing changed.

A `review` whose brief lacks `## plan_path` or `## plan_hash` reports what git says in its working folder: the
porcelain, the commits of `<## base_branch>..HEAD` and those of them that carry `Plan-Hash: <## plan_hash>` (none with
no such section). When the scripted stand-in's review-fail marker names the brief's `## branch`, its porcelain is
`REVIEW_FAIL_PORCELAIN` instead.

Every other launch replaces itself with `<python> <bin>/fake_claude.py`, its arguments, working folder and environment
unchanged. A brief it cannot read exits non-zero with a message on stderr, writing nothing. Standard library only.
"""

import importlib.util
import json
import os
import sys
from pathlib import Path
from types import ModuleType

ANSWERS = "fake-flow-answers"
"""The JSON file, in the repository's git common dir, of the answers each own step gives, first entry first."""

BUILT_IN = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review", "fix", "resolve")
"""The agent phases the engine owns; every other agent phase is a repository's own step."""

PLANLESS = ("plan_path", "plan_hash")
"""The sections whose absence makes an `implement` or a `review` this stand-in's to play."""

REPORT = "the flow stand-in played this step from the brief and from git alone"
"""The fixed text of an `implement` report and a `review` fix summary."""

REVIEW_FAIL_PORCELAIN = "?? fake-flow: the review-fail marker names this branch"
"""The porcelain a planless `review` reports for a branch the review-fail marker names."""


def scripted() -> ModuleType:
    """The copy `<bin>/fake_claude.py`, loaded as a module and not run."""
    path = Path(__file__).with_name("fake_claude.py")
    spec = importlib.util.spec_from_file_location("fake_claude", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"fake flow agent: cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def own_answer(fake: ModuleType, cwd: Path, step: str) -> dict[str, object]:
    """The first answer `ANSWERS` holds for `step`, the file written back without it; `ok` and no feedback when none."""
    path = fake._common_dir_file(cwd, ANSWERS)
    table = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    queue = table.get(step) or []
    if not queue:
        return {"ok": True, "feedback": ""}
    table[step] = queue[1:]
    path.write_text(json.dumps(table), encoding="utf-8")
    return {"ok": bool(queue[0]["ok"]), "feedback": str(queue[0]["feedback"])}


def implement(fake: ModuleType, cwd: Path, found: dict[str, str], payload: dict) -> dict:
    """Commit `IMPLEMENTATION.md` naming the card, tagged with the brief's plan hash when it has one."""
    digest = found.get("plan_hash", "").strip()
    (cwd / fake.IMPLEMENTATION_NAME).write_text(f"# implementation of {found.get('card', '').strip()}\n", encoding="utf-8")
    fake.git(cwd, "add", "-A")
    resumed = fake.git(cwd, "status", "--porcelain").strip() == ""
    if not resumed:
        trailer = f"\n\nPlan-Hash: {digest}" if digest else ""
        fake.git(cwd, "commit", "-m", f"feat: implement this card{trailer}")
    return fake.override(
        payload, blocked=False, blocked_reason=None, resumed=resumed, plan_hash=digest, report=REPORT,
    )


def review(fake: ModuleType, cwd: Path, found: dict[str, str], payload: dict) -> dict:
    """Report the porcelain and the commit counts of `<## base_branch>..HEAD`, failing a branch the marker names."""
    digest = found.get("plan_hash", "").strip()
    base = fake._section(found, "base_branch", "review")
    branch = fake._section(found, "branch", "review")
    revisions = fake.git(cwd, "rev-list", f"{base}..HEAD").split()
    tagged = [
        revision for revision in revisions
        if digest and f"Plan-Hash: {digest}" in fake.git(cwd, "show", "-s", "--format=%B", revision)
    ]
    failing = branch in fake.review_fail_branches(cwd)
    porcelain = REVIEW_FAIL_PORCELAIN if failing else fake.git(cwd, "status", "--porcelain").strip()
    return fake.override(
        payload, findings=[], unresolved_blockers=[], fix_summary=REPORT, porcelain=porcelain,
        commit_count=len(revisions), tagged_count=len(tagged), plan_hash=digest,
    )


def main(argv: list[str]) -> int:
    """Play an own step, a planless `implement` or a planless `review`, or hand the launch to `fake_claude.py`."""
    fake = scripted()
    try:
        text = fake.prompt_path_from_argv(argv).read_text(encoding="utf-8")
        phase = fake.phase_of(text)
        result_path = fake.result_path_of(text)
        payload = fake.payload_from_schema(fake.schema_of(text))
    except (fake.FakeClaudeError, OSError) as error:
        sys.stderr.write(f"fake flow agent: {error}\n")
        return 2
    found = fake.sections(text)
    planless = any(name not in found for name in PLANLESS)
    cwd = Path(os.getcwd())
    if phase not in BUILT_IN:
        answer = fake.override(payload, **own_answer(fake, cwd, phase))
    elif phase == "implement" and planless:
        answer = implement(fake, cwd, found, payload)
    elif phase == "review" and planless:
        answer = review(fake, cwd, found, payload)
    else:
        script = Path(__file__).with_name("fake_claude.py")
        os.execv(sys.executable, [sys.executable, str(script), *argv])
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(answer, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 4: Run the tests to see them pass**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/acceptance/test_workflow_profile.py
uv run ruff check tests/acceptance/test_workflow_profile.py tests/acceptance/fake_flow_agent.py
uv run xarch where tests/acceptance/fake_flow_agent.py
```
Expected: `2 passed`; `All checks passed!`; `xarch where` says `kind: support, acceptance tier` and
`test code: from tests/acceptance/ only`.

- [ ] **Step 5: Commit**

```bash
git add tests/acceptance/fake_flow_agent.py tests/acceptance/test_workflow_profile.py
git commit -m "acceptance: a repository states its flow: the bench, section 1's flow, no table

Plan-Hash: <the ## plan_hash of your brief>"
```

---

### Task 2: A blocking own step loops back, then escalates when it keeps saying no

**Files:**
- Modify: `tests/acceptance/test_workflow_profile.py` (append at the end)

**Interfaces:**
- Consumes: `Trial`, `trial`, `owners_flow`, `done`, `escalated_at` (Task 1).
- Produces: the constant `FEEDBACK: str`.

- [ ] **Step 1: Append the tests**

Append to the end of `tests/acceptance/test_workflow_profile.py` (two blank lines before it):

```python
FEEDBACK = "the diff logs the token; log only its last four characters"
"""What a blocking own step asks the coder to change."""


def test_a_blocking_step_sends_the_coder_back(trial: Trial) -> None:
    owners_flow(trial)
    trial.answers({"security_review": [{"ok": False, "feedback": FEEDBACK}]})

    code, envelope = trial.run_card()

    run_id = done(code, envelope)
    attempts = trial.attempts(run_id)
    assert {"implement.1", "implement.2", "security_review.1", "security_review.2"} <= attempts, attempts
    assert ("implement.3" in attempts, "security_review.3" in attempts) == (False, False), attempts
    assert (FEEDBACK in trial.brief(run_id, "implement.1"), FEEDBACK in trial.brief(run_id, "implement.2")) == (
        False, True,
    )


def test_a_blocking_step_that_keeps_saying_no_escalates_with_its_feedback(trial: Trial) -> None:
    owners_flow(trial)
    trial.answers({"security_review": [{"ok": False, "feedback": FEEDBACK}, {"ok": False, "feedback": FEEDBACK}]})

    code, envelope = trial.run_card()

    escalated_at(code, envelope, "security_review")
    assert FEEDBACK in envelope["data"]["detail"], envelope
```

- [ ] **Step 2: Run them**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/acceptance/test_workflow_profile.py -k "blocking_step"
```
Expected: `2 passed`. These prove landed behaviour (spec §4's `blocks`/`on_fail`/`feedback`, a default `max_loops`
of 1), so no RED is expected. A failure is an earlier card's defect: see "What the planner verified".

- [ ] **Step 3: Commit**

```bash
git add tests/acceptance/test_workflow_profile.py
git commit -m "acceptance: a repository states its flow: a blocking step sends the coder back

Plan-Hash: <the ## plan_hash of your brief>"
```

---

### Task 3: The quick flow is chosen by `--workflow`, and a resume keeps it

**Files:**
- Modify: `tests/acceptance/test_workflow_profile.py` (append at the end)

**Interfaces:**
- Consumes: `Trial` (`seed`, `run_card`, `resume`, `status`, `brief`, `config`, `attempts`, `comments`,
  `fail_review`, `pass_review`), `done`, `escalated_at`, `branch_of`, `PREFIX` (Task 1).
- Produces: the constants `QUICK_FLOW: str` (used again by Task 8) and `QUICK: list[str]`.

- [ ] **Step 1: Append the tests**

Append to the end of `tests/acceptance/test_workflow_profile.py`:

```python
QUICK_FLOW = 'version = 1\n\n[workflow.quick]\nremove = ["spec", "validate_spec", "plan", "validate_plan"]\n'
"""A profile whose one flow, `quick`, leaves out the documents."""

QUICK = ["worktree", "explore", "mark_in_progress", "implement", "review", "verify", "mark_done"]
"""The phases of a card run of the flow `quick`."""


def test_the_quick_flow_is_chosen_by_the_flag(trial: Trial) -> None:
    trial.seed(QUICK_FLOW)

    code, envelope = trial.run_card("--workflow", "quick")

    run_id = done(code, envelope)
    assert trial.status(run_id) == QUICK
    brief = trial.brief(run_id, "implement.1")
    assert ("\n## card\n" in brief, "\n## plan_path\n" in brief) == (True, False), brief
    assert trial.config(run_id)["task_edits"]["name"] == "quick"


def test_a_resumed_quick_flow_run_keeps_its_flow(trial: Trial) -> None:
    trial.seed(QUICK_FLOW)
    trial.fail_review(branch_of(trial))
    code, envelope = trial.run_card("--workflow", "quick")
    run_id = escalated_at(code, envelope, "review")
    assert f"next: `unlit resume {run_id}`" in trial.comments()[-1]
    trial.pass_review()

    code, envelope = trial.resume(run_id)

    assert done(code, envelope) == run_id
    assert trial.status(run_id) == QUICK
    assert {"review.1", "review.2"} <= trial.attempts(run_id)
    assert trial.config(run_id)["task_edits"]["name"] == "quick"
```

The quick-flow `review` brief has no `## plan_path`, so the flow stand-in plays it; it honours the scripted
stand-in's review-fail marker (`<repo>/.git/fake-claude-review-fail`) by reporting a dirty porcelain, which the
`review_commits` gate refuses, so the run escalates at `review`.

- [ ] **Step 2: Run them**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/acceptance/test_workflow_profile.py -k "quick"
```
Expected: `2 passed` (landed behaviour; no RED expected).

- [ ] **Step 3: Commit**

```bash
git add tests/acceptance/test_workflow_profile.py
git commit -m "acceptance: a repository states its flow: the quick flow by --workflow, kept on resume

Plan-Hash: <the ## plan_hash of your brief>"
```

---

### Task 4: A command step fails once and loops back

**Files:**
- Modify: `tests/acceptance/test_workflow_profile.py` (append at the end)

**Interfaces:**
- Consumes: `Trial` (`seed`, `run_card`, `status`, `attempts`, `folder`, `brief`), `done` (Task 1).
- Produces: the constants `BUILD_FAILED: str`, `BUILD_SCRIPT: str`.

- [ ] **Step 1: Append the test**

Append to the end of `tests/acceptance/test_workflow_profile.py`:

```python
BUILD_FAILED = "build: the first build always fails"
"""The line `build.py` prints when it fails."""

BUILD_SCRIPT = (
    "import pathlib\n"
    "import sys\n"
    "marker = pathlib.Path(sys.argv[1])\n"
    "if not marker.exists():\n"
    "    marker.touch()\n"
    f"    print({BUILD_FAILED!r})\n"
    "    sys.exit(1)\n"
    "print('build ok')\n"
)
"""A build that fails the first time it runs and passes every time after: its argument is the file it leaves behind."""


def test_a_command_step_fails_once_and_loops_back(trial: Trial, tmp_path: Path) -> None:
    command = f"{sys.executable} build.py {tmp_path / 'built-once'}"
    trial.seed(
        'version = 1\n\n[workflow.task.step.build]\nafter = "implement"\n'
        f'run = [{json.dumps(command)}]\non_fail = "implement"\n',
        {"build.py": BUILD_SCRIPT},
    )

    code, envelope = trial.run_card()

    run_id = done(code, envelope)
    phases = trial.status(run_id)
    assert phases[phases.index("implement") + 1] == "build", phases
    attempts = trial.attempts(run_id)
    assert {"implement.1", "implement.2", "build.1", "build.2"} <= attempts, attempts
    assert BUILD_FAILED in (trial.folder(run_id) / "build.1" / "stdout.log").read_text(encoding="utf-8")
    assert (BUILD_FAILED in trial.brief(run_id, "implement.1"), BUILD_FAILED in trial.brief(run_id, "implement.2")) == (
        False, True,
    )
```

The marker `built-once` lives under `tmp_path`, outside the repository, so no worktree is dirtied. The command is
`<sys.executable> build.py <tmp>/built-once`, written as a TOML string with `json.dumps` (a JSON string is a valid TOML
basic string). `build.1/stdout.log` holds the failing run's output (fact 2 above); the second `implement` changes
nothing and answers `resumed`, which the built-in gate accepts.

- [ ] **Step 2: Run it**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/acceptance/test_workflow_profile.py -k "command_step"
```
Expected: `1 passed` (landed behaviour; no RED expected).

- [ ] **Step 3: Commit**

```bash
git add tests/acceptance/test_workflow_profile.py
git commit -m "acceptance: a repository states its flow: a command step loops back

Plan-Hash: <the ## plan_hash of your brief>"
```

---

### Task 5: A spec without a plan lands on the branch

**Files:**
- Modify: `tests/acceptance/test_workflow_profile.py` (append at the end)

**Interfaces:**
- Consumes: `Trial` (`seed`, `run_card`, `status`), `git`, `done` (Task 1).
- Produces: nothing new.

- [ ] **Step 1: Append the test**

Append to the end of `tests/acceptance/test_workflow_profile.py`:

```python
def test_a_spec_without_a_plan_lands_on_the_branch(trial: Trial) -> None:
    trial.seed('version = 1\n\n[workflow.task]\nsteps = ["explore", "spec", "implement", "review"]\n')

    code, envelope = trial.run_card()

    run_id = done(code, envelope)
    assert trial.status(run_id) == [
        "worktree", "explore", "mark_in_progress", "spec", "docs_commit", "implement", "review", "verify", "mark_done",
    ]
    messages = [
        git(trial.repo, "show", "-s", "--format=%B", commit)
        for commit in git(trial.repo, "rev-list", f"main..{envelope['data']['branch']}").split()
    ]
    specs = [message for message in messages if message.startswith("docs: add spec for ")]
    assert len(specs) == 1, messages
    hashes = {line for message in messages for line in message.splitlines() if line.startswith("Plan-Hash: ")}
    assert len(hashes) == 1 and all(next(iter(hashes)) in message.splitlines() for message in messages), messages
    assert git(Path(envelope["data"]["worktree"]), "status", "--porcelain") == ""
```

Here `implement` and `review` briefs carry `## spec_path` and `## plan_hash` (the spec's hash) but no `## plan_path`,
so the flow stand-in plays both: `implement` tags its commit with the brief's `## plan_hash`, `review` counts the
tagged commits, so the `review_commits` and `plan_hash` gates judge real git. The spec commit is
`docs: add spec for A` with `Plan-Hash: <hash>`.

- [ ] **Step 2: Run it**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/acceptance/test_workflow_profile.py -k "spec_without_a_plan"
```
Expected: `1 passed` (landed behaviour; no RED expected).

- [ ] **Step 3: Commit**

```bash
git add tests/acceptance/test_workflow_profile.py
git commit -m "acceptance: a repository states its flow: a spec without a plan

Plan-Hash: <the ## plan_hash of your brief>"
```

---

### Task 6: Advice reaches the card, and a flow without verify says so

**Files:**
- Modify: `tests/acceptance/test_workflow_profile.py` (append at the end)

**Interfaces:**
- Consumes: `Trial` (`seed`, `answers`, `run_card` with `verify=False`, `status`, `comments`), `done` (Task 1).
- Produces: nothing new.

- [ ] **Step 1: Append the tests**

Append to the end of `tests/acceptance/test_workflow_profile.py`:

```python
def test_advice_reaches_the_card(trial: Trial) -> None:
    trial.seed(
        'version = 1\n\n[workflow.task.step.changelog]\nafter = "review"\nprompt = ".unlit/prompts/changelog.md"\n'
        "blocks = false\n",
        {".unlit/prompts/changelog.md": "Say whether CHANGELOG.md names this change.\n"},
    )
    trial.answers({"changelog": [{"ok": False, "feedback": "add a line to CHANGELOG.md"}]})

    code, envelope = trial.run_card()

    done(code, envelope)
    assert "advice (changelog): add a line to CHANGELOG.md" in trial.comments()[-1]


def test_a_flow_without_verify_says_so(trial: Trial) -> None:
    trial.seed("version = 1\n\n[workflow.task]\nverify = false\n")

    code, envelope = trial.run_card(verify=False)

    run_id = done(code, envelope)
    assert "verify" not in trial.status(run_id)
    warning = f"no verification: this flow has no verify step, so no suite ran on {envelope['data']['branch']}"
    assert warning in envelope["data"]["warnings"], envelope
    assert "verified: nothing (this flow has no verify step)" in trial.comments()[-1]
```

`run_card(verify=False)` passes no `--verify` and no `--allow-no-verification` (Review Focus 4): `done` asserts exit
code 0 before anything else.

- [ ] **Step 2: Run them**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/acceptance/test_workflow_profile.py -k "advice or without_verify"
```
Expected: `2 passed` (landed behaviour; no RED expected).

- [ ] **Step 3: Commit**

```bash
git add tests/acceptance/test_workflow_profile.py
git commit -m "acceptance: a repository states its flow: advice in the comment, no verify

Plan-Hash: <the ## plan_hash of your brief>"
```

---

### Task 7: A prompt edited after the run started does not change its resume

**Files:**
- Modify: `tests/acceptance/test_workflow_profile.py` (append at the end)

**Interfaces:**
- Consumes: `Trial` (`seed`, `fail_review`, `pass_review`, `run_card`, `resume`, `attempts`, `brief`), `done`,
  `escalated_at`, `branch_of` (Task 1).
- Produces: the constants `FIRST_REVIEW: str`, `SECOND_REVIEW: str`.

- [ ] **Step 1: Append the test**

Append to the end of `tests/acceptance/test_workflow_profile.py`:

```python
FIRST_REVIEW = "Review this card's branch: first edition of the repository's review prompt.\n"
"""The review prompt the run starts with."""

SECOND_REVIEW = "Review this card's branch: second edition, written after the run started.\n"
"""The review prompt written into the checkout after the run escalated."""


def test_a_prompt_edited_after_the_run_started_does_not_change_its_resume(trial: Trial) -> None:
    trial.seed(
        'version = 1\n\n[workflow.task.step.review]\nprompt = ".unlit/prompts/review.md"\n',
        {".unlit/prompts/review.md": FIRST_REVIEW},
    )
    trial.fail_review(branch_of(trial))
    code, envelope = trial.run_card()
    run_id = escalated_at(code, envelope, "review")
    before = trial.attempts(run_id)
    trial.pass_review()
    (trial.repo / ".unlit" / "prompts" / "review.md").write_text(SECOND_REVIEW, encoding="utf-8")

    code, envelope = trial.resume(run_id)

    assert done(code, envelope) == run_id
    made = sorted(name for name in trial.attempts(run_id) - before if name.startswith("review."))
    assert made, trial.attempts(run_id)
    brief = trial.brief(run_id, made[-1])
    assert (brief.startswith(FIRST_REVIEW), SECOND_REVIEW.strip() in brief) == (True, False), brief
```

This flow keeps the built-in steps, so the `review` brief carries `## plan_path` and the **scripted** stand-in plays
it (through the flow stand-in's hand-off), honouring the review-fail marker. The built-in `review` has no retry and no
`on_fail`, so one failing review escalates the card. The rewrite of `review.md` is in the checkout the profile is read
from and is not committed; the resumed brief must start with the first edition (a repository prompt replaces the
role's `system.md`, so the brief starts with the prompt's text).

- [ ] **Step 2: Run it**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/acceptance/test_workflow_profile.py -k "prompt_edited"
```
Expected: `1 passed` (landed behaviour; no RED expected).

- [ ] **Step 3: Commit**

```bash
git add tests/acceptance/test_workflow_profile.py
git commit -m "acceptance: a repository states its flow: a resume keeps the recorded prompt

Plan-Hash: <the ## plan_hash of your brief>"
```

---

### Task 8: A missing prompt and an unknown flow are refused before any git call

**Files:**
- Modify: `tests/acceptance/test_workflow_profile.py` (append at the end)

**Interfaces:**
- Consumes: `Trial` (`seed`, `run_card`, `run_args`, `invoke`, `refs`, `run_rows`, `app`, `repo`), `owners_flow`
  (Task 1); `QUICK_FLOW` (Task 3).
- Produces: the constants `MISSING_KEY: str`, `MISSING_MESSAGE: str`.

- [ ] **Step 1: Append the tests**

Append to the end of `tests/acceptance/test_workflow_profile.py`:

```python
MISSING_KEY = "workflow.task.step.security_review.prompt"
"""The key of a security step whose prompt names no file."""

MISSING_MESSAGE = "names no file: .unlit/prompts/missing.md"
"""The problem of a security step whose prompt names no file."""


def test_a_missing_prompt_refuses_the_run_and_the_check_alike(trial: Trial) -> None:
    owners_flow(trial, ".unlit/prompts/missing.md")
    before = trial.refs()

    code, envelope = trial.run_card()
    checked, report = trial.invoke("profile", "check", str(trial.repo))

    assert (code, envelope["error"]["type"]) == (3, "InvalidProfileError"), envelope
    assert f"{MISSING_KEY}: {MISSING_MESSAGE}" in envelope["error"]["message"], envelope
    assert (checked, report["error"]["type"]) == (1, "ProfileInvalid"), report
    assert {"key": MISSING_KEY, "message": MISSING_MESSAGE} in report["error"]["problems"], report
    assert (trial.run_rows(), trial.refs()) == ([], before)


def test_an_unknown_workflow_is_refused(trial: Trial) -> None:
    trial.seed(QUICK_FLOW)
    before = trial.refs()

    result = CliRunner(env={"COLUMNS": "1000"}).invoke(
        trial.app.cli, trial.run_args("--workflow", "nope"), obj=trial.app,
    )

    said = " ".join(result.output.replace("│", " ").split())
    assert result.exit_code == 2, result.output
    assert f"'--workflow': names no workflow of {trial.repo / 'unlit.toml'}; it has: quick" in said, said
    assert (trial.run_rows(), trial.refs()) == ([], before)
```

The unknown-flow path has no JSON envelope: typer prints a usage error and exits 2, so the test reads the output text
(fact 1 above: the landed text is `names no workflow of <repo>/unlit.toml; it has: quick`, which wins over the
spec's `'nope' names no flow of the profile`). `run_rows()` is `[]` both when `runs.db` does not exist and when it
holds no row; `refs()` unchanged is the "before any git call" of the parent spec §5 point 5 (the seed commit is made
before `before` is read).

- [ ] **Step 2: Run them**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/acceptance/test_workflow_profile.py -k "missing_prompt or unknown_workflow"
```
Expected: `2 passed` (landed behaviour; no RED expected).

- [ ] **Step 3: Commit**

```bash
git add tests/acceptance/test_workflow_profile.py
git commit -m "acceptance: a repository states its flow: a missing prompt and an unknown flow

Note: the landed --workflow refusal reads 'names no workflow of <repo>/unlit.toml; it has: ...'
(run_flags_service.py), not the card's \"'nope' names no flow of the profile\"; the landed text is asserted.

Plan-Hash: <the ## plan_hash of your brief>"
```

---

### Task 9: The gates

**Files:** none changed unless a gate fails.

- [ ] **Step 1: Run the whole file and check its count**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 900 uv run pytest -q tests/acceptance/test_workflow_profile.py
```
Expected: `13 passed`.

- [ ] **Step 2: Check nothing under `tests/scenario/` changed**

Run:
```bash
git diff --stat main...HEAD -- tests/scenario/
git status --porcelain tests/scenario/
```
Expected: both print nothing. (No `#` comment is checked by the `xarch` guard `no-comments` in Step 3.)

- [ ] **Step 3: Run the three gates**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all tests pass (the planner saw 15879 passed on the prototype), `All checks passed!`,
`OK: no violations`.

- [ ] **Step 4: Commit only if a gate needed a fix**

If Step 3 needed a change, commit it with the message
`acceptance: a repository states its flow: <what the gate needed>` and the trailer
`Plan-Hash: <the ## plan_hash of your brief>`, naming any earlier card's defect fixed on the way. Otherwise there is
nothing to commit.

---

## Self-review against the spec

| Spec item | Where |
|---|---|
| §3 files, imports nothing from other test files, only the paths of `fake_claude.py` and `fake_flow_agent.py` | Task 1 (`STAND_IN`, `FLOW_STAND_IN`, `shutil.copyfile`, fixture writes `#!<python>` + stand-in) |
| §4 points 1–7 of the stand-in | Task 1 Step 3 (`main`, `own_answer`, `implement`, `review`, hand-off by `os.execv`, exit 2 on an unreadable brief) |
| §5.1 bench: `bin/claude`, `bin/fake_claude.py`, repo, one card, `seed`, `run_card(*extra, verify=True)`, the readers | Task 1 Step 1 |
| Test 1 + Review Focus 1, 5 | Task 1 |
| Test 2 + Review Focus 3 | Task 2 |
| Test 3 + Review Focus 2 | Task 3 |
| Test 4 | Task 4 |
| Test 5 | Task 5 |
| Tests 6, 7 + Review Focus 4 | Task 6 |
| Test 8 | Task 7 |
| Tests 9, 10 | Task 8 |
| Test 11 (digest via `workflow show`, every checkpoint row of `task`, no `task_edits`) | Task 1 |
| §6 error paths | Tasks 2, 4, 6, 7, 8 |
| Gates | Task 9 |
| Commit message `acceptance: a repository states its flow` + `Plan-Hash` + defects noted | each task's commit step; Task 8 notes the landed-text deviation |
<!-- task-pipeline: validated -->
