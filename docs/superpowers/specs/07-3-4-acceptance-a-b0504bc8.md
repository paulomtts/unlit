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
