# RC.11 tests(runs): one card runs to done through the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One task card runs from `worktree` to `mark_done` through the real `runs`, `workflow`, `runstore`, `harness`
and `board` code, wired by `build_app`, over the edge fakes with real `git`, and ends `done` on a real board read.

**Architecture:** A new integration test in `tests/modules/runs/application/` seeds a real `git` repository in the
sandbox, seeds the board through the real CLI (`CliRunner`), settles and starts a card run through `app.runs`, and
asserts the `RunReported` status and a real board read. Five gaps in the edge fakes and the agent stand-in
(`FakeProcesses.pid`, `FakeCommandRunner(passing=...)`, `ScriptedAgent` explore/spec/plan/review values) are closed one
task each, each with its own test; the runstore `Processes` port gains the `pid` it is already used for.

**Tech Stack:** Python 3.13, pytest, `typer.testing.CliRunner`, real `git` via `subprocess`, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-11-tests-runs-one-a97719cc.md` (prepended in full below, under "The spec").

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- No wall clock in tests; only `wait_until` in `tests/modules/runstore/wait.py` waits on a deadline.
- `uv run xarch where <path>` before creating a new file (already checked for both new files: integration tier,
  "test code: from tests/modules/runs/ only", "fakes: may import tests/fakes/").
- Never edit `tests/scenario/`, `tests/soak/`, the profile (`architecture/unlit/unlit.yaml`),
  `tests/architecture/test_rules.py` or `tests/architecture/test_fakes_are_edges.py`. No new `Fake*` class.
- No fake of `unlit`'s own code, disk or SQLite. A runs integration test imports only `unlit.modules.runs.contract`,
  `unlit.bootstrap.*`, `typer.testing` and `tests.fakes.*` (no board/projects contract, no `workflow.domain`).
- The only change in `unlit/` is the `pid` declaration on `unlit/modules/runstore/application/ports/processes.py`.
- Each test reports its time; any test over 1 s is named in the report. Suite budget: 300 s.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run long commands with `timeout` (e.g. `timeout 600 uv run pytest -q`). Never `pkill`/`killall`.
- Final commit message: `tests(runs): one card runs to done through the real code`; body has the measured time, the
  five section 3 deviations, and `Dropped: none`. Commits made by hand on this card branch need the `Plan-Hash` trailer
  (`Plan-Hash: <hash>`, the 8-hex hash the run's `docs_commit` step recorded for this plan; read it with
  `git log -1 --format=%B -- docs/superpowers/plans/rc-11-tests-runs-one-a97719cc.md`).

## Review Focus

1. **An explore whose `Answers` names `summary` or `verification`** — the test's value must win over the computed one
   (a test that scripts a short summary to provoke the gate must still get it). Pinned in Task 3
   (`test_an_explore_answer_overrides_the_computed_summary_and_suite`).
2. **A plan brief whose `## plan_path` section is empty** — nothing must be written and `path` stays `""`, not a write
   to `cwd` itself. Pinned in Task 4 (`test_a_plan_without_a_plan_path_writes_no_document`).
3. **A review branch carrying a commit without the trailer, or a dirty tree** — `tagged_count` must count only commits
   with the `Plan-Hash: <hash>` line and `porcelain` must show the untracked file, so the real `review_gate` can block.
   Pinned in Task 5 (`test_a_review_counts_only_the_commits_that_carry_the_plan_hash`).
4. **A review whose `git` fails (base branch missing)** — it must raise `CalledProcessError` and write neither the
   result nor the stdout line, as RC.10 set for `implement`. Pinned in Task 5
   (`test_a_review_whose_git_fails_raises_and_writes_no_result`).
5. **A review `Answers` that sets a count** — the scripted count must override the computed one, so a later test can
   provoke the Plan-Hash gate. Pinned in Task 5 (`test_a_review_answer_overrides_the_computed_counts`).

---

## The spec

The spec `docs/superpowers/specs/rc-11-tests-runs-one-a97719cc.md`, copied verbatim. Where this plan names a
landed contract name, it was checked against the code on this branch.

> # RC.11 tests(runs): one card runs to done through the real code: design
>
> Card `a97719cc` (milestone M09 Real-code tests, story SA Foundations). Plan: Story A, Task 11 of
> `docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`, lines 475-504). Parent spec:
> `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`), called **RCT** below. Neither file
> is in this checkout's tree. Read them with `git show f649c345:<path>`. RC.09 and RC.10 (`ScriptedAgent`, its plays,
> and its `implement`/`resolve` work with real `git`) are on this branch. Their designs are
> `docs/superpowers/specs/rc-09-tests-a-scripted-6240ade3.md` and `rc-10-tests-the-fc90cfd0.md`.
>
> ## 1. Goal
>
> One task card runs from `worktree` to `mark_done` through the real `runs`, `workflow`, `runstore`, `harness` and
> `board` code, wired by `build_app`, over the edge fakes, with real `git` in a sandbox repository. The run ends `done`,
> and a real read of the board shows the card `done`. This proves that the rig carries a whole run. Its time is the
> number that Story G (Task 52 onward) plans with (plan lines 475-477 and 693-724).
>
> When the explore step drove this run, it stopped at five places where an edge fake does not do what the real code
> needs. This card closes each gap as a behaviour of an **edge fake** (`FakeProcesses`, `FakeCommandRunner`) or of the
> agent stand-in (`ScriptedAgent`). Each gap gets its own test. It also closes one typing gap in `unlit/` that the test
> shows (section 4.6).
>
> ## 2. Inherited constraints
>
> - RCT 5.3 (lines 364-401): `SANDBOX`, `DATA`, `REPO`, `NOW`, `fake_edges(real_git=...)`, `wired_app`,
>   `fresh_sandbox()`. Each module's `tests/modules/<module>/application/conftest.py` calls `fresh_sandbox()` in an
>   autouse fixture.
> - RCT 5.4 (lines 403-430): `Passes()` "writes a schema-shaped result that passes". Thus the fixes that let a passing
>   run go through `explore`, `spec`, `plan` and `review` belong in `ScriptedAgent`, not in per-test `Answers`. The
>   agent imports nothing from `tests/scenario/`. Read `tests/scenario/fake_claude.py` for reference only.
> - RCT 5.5 (lines 432-440): runs tests use real `git` in a repository in the sandbox (`real_git=True`). The
>   template-repository copy is Task 52's lever, not this card's.
> - RCT 3.1 and 4.1 (lines 53-91, 215-228): the edges are the ten fakes of 4.1 plus `Mock(spec=Reexec)`. No fake of
>   `unlit`'s own code, disk or SQLite. `tests/architecture/test_fakes_are_edges.py` allows no new `Fake*` class.
> - RCT 2 (lines 24-49), fact 2: an integration test may import only what `controller/` may, plus `bootstrap/`
>   (`architecture/unlit/unlit.yaml:252`, `tiers.integration.imports.also: [parts.bootstrap]`). The profile is not
>   edited.
> - RCT 8 (lines 476-493): each batch reports any test over 1 s. The suite budget is 300 s.
> - Plan Global Constraints (lines 20-36) and the card's rules: no `#` comments; docstrings state the contract only;
>   no wall clock in tests; `uv run xarch where <path>` before a new file; three gates green; never edit
>   `tests/scenario/`, `tests/soak/`, the profile or `tests/architecture/test_rules.py`.
>
> ## 3. Where the code and the plan disagree (the code wins)
>
> The commit message and the report must name each of these.
>
> 1. **Seeding through `app.board` / `app.projects` is refused.** The plan says "registers the project, adds one card
>    through `app.board`". In a runs integration test, `xarch check --strict` refuses an import of the board or
>    projects `contract/` ("a test of controller/ (integration tier) may not import contract/ of modules/board").
>    The test seeds the project and the cards through the real CLI instead:
>    `typer.testing.CliRunner().invoke(app.cli, [...], obj=app)`, as `tests/acceptance/test_checker_loop.py:84-86`
>    does. This was checked: a runs test that imports `typer.testing`, `unlit.modules.runs.contract` and `tests.fakes.*`
>    passes `xarch check --strict`.
> 2. **The card's status is read through the runs port.** The test reads it with
>    `app.ports.runs.board.show(card_id, repo_dir=REPO).status`. This is the runs module's own `RunsBoard` port
>    (`unlit/modules/runs/application/ports/runs_board.py`), which needs no board import.
> 3. **`CommandResult` cannot be imported in a runs test.** It lives in `unlit.modules.workflow.domain`. `xarch` refuses
>    the import ("test domain/ of modules/workflow from the folder that mirrors it"; this was checked). So
>    `FakeCommandRunner` gets a way to answer a command with exit 0 without the caller building a `CommandResult`
>    (section 4.2).
> 4. **The card is a subtask.** A parentless card is refused (`ParentlessCard`), so the test adds a milestone, a story
>    and then the card, as the bench in `test_checker_loop.py` does.
> 5. **A harness test cannot call the workflow gates.** `xarch check --strict` refuses an import of
>    `unlit.modules.workflow.application.logic.gates` from `tests/modules/harness/application/` ("a test of controller/
>    (integration tier) may not import logic/ of modules/workflow"; this was checked). So the `ScriptedAgent` tests of
>    section 5 assert the values the agent writes, and the real `exploration_output_gate` and `review_gate` are proved
>    only by the wired run, which goes through both. No test copies a gate's rule (no `len(...) >= 60` assert).
>
> ## 4. Observable behaviour
>
> ### 4.1 `FakeProcesses.pid()`
>
> - `FakeProcesses(host, alive=None, *, pid=None).pid()` returns `pid` when given, else `os.getpid()`.
> - `host()` and `alive()` are unchanged. The default `alive` map (this process's pid, alive) stays.
> - The class docstring states the new method.
> - Why: `Lease` (`unlit/modules/runstore/adapters/live_control.py:27-34,96`) calls `processes.pid()`. Without it the
>   run fails with `AttributeError` before the first phase.
>
> ### 4.2 `FakeCommandRunner(passing=...)`
>
> - A new keyword `passing: Iterable[Sequence[str]] = ()`. Each element is a `when` that is answered with
>   `CommandResult(0, "", "")`. It is tried after every pair of `answers`, in the order given, with the same matching
>   rule (every `when` token is an element of `argv`).
> - A call still goes to `calls`, and an argv that matches nothing still raises `AssertionError`.
> - The class docstring states the keyword.
> - `directories` is unchanged. The test passes the worktree path as data (section 5).
>
> ### 4.3 `ScriptedAgent`: a passing `explore`
>
> The play is `Passes()`, or `Answers(fields)` where `fields` does not name the field.
>
> - `summary` is a fixed sentence of at least `MIN_SUMMARY_LENGTH` (60) characters that is not a placeholder
>   (`unlit/modules/workflow/application/logic/gates.py:40-42,234-244`). Export it as a module constant,
>   `EXPLORE_SUMMARY`.
> - `verification.full_suite` is the JSON list in the brief's `## verification` section, copied exactly. When the brief
>   has no such section, or the section is empty, it is `[]`. This is the value that `exploration_output_gate`
>   (`gates.py:246-260`) compares with the provided suite.
> - `refused` stays `false` and `reason` stays `null`, as before.
>
> ### 4.4 `ScriptedAgent`: a passing `spec` or `plan` writes its document
>
> - A `spec` launch writes a file at `cwd / <## spec_path>`. A `plan` launch writes a file at `cwd / <## plan_path>`.
>   The file's folders are made, and any old file is replaced. The content is one line that names the phase and the
>   path.
> - The result's `path` field is set to that same relative path.
> - A brief with no such section, or an empty one, writes no document (the result is as before).
> - The document is written whether or not `cwd` is a `git` work tree. It is not committed: `docs_commit` (a step of
>   the real workflow) commits it.
> - Why: `mark_validated` reads both documents and escalates with `FileNotFoundError` when either is missing.
>
> ### 4.5 `ScriptedAgent`: a passing `review` counts the branch
>
> Only when `cwd` is a `git` work tree:
>
> - `commit_count` is the number of commits `git rev-list <## base_branch>..HEAD` lists.
> - `tagged_count` is the number of those commits whose message has the line `Plan-Hash: <## plan_hash>`.
> - `porcelain` is the output of `git status --porcelain`, stripped (`""` after a clean implement).
> - When the review schema has a top-level `plan_hash` property, it is the brief's `## plan_hash`.
>
> Outside a work tree, a review keeps the generic passing payload (counts `0`). An `Answers(fields)` value always
> overrides a computed one. A `git` command that fails here raises `subprocess.CalledProcessError`, and then no result
> and no `stdout_path` line are written. This is the same rule RC.10 set for `implement`.
>
> ### 4.6 The runstore `Processes` port declares `pid`
>
> `unlit/modules/runstore/application/ports/processes.py` declares `pid() -> int` ("This process's pid."), beside `host`
> and `alive`. `Edges.processes` (`unlit/bootstrap/edges.py:56`) is typed by this port and is handed to `Lease`, whose
> own Protocol needs `pid`. Without this, the port lies about what the wiring asks of it. `LocalProcesses.pid`
> (`unlit/infra/processes.py:12`) already exists, so production behaviour does not change. This is not a deviation from
> `am`, so `engine-deviations.md` does not change. If `xarch check --strict` refuses the added method, remove it, keep
> 4.1, and name the refusal in the report.
>
> ### 4.7 The wired run
>
> `tests/modules/runs/application/test_wired_card.py::test_a_card_runs_to_done_through_the_real_workflow_store_and_board`:
>
> - **Given:**
>   - `fake_edges(real_git=True, launcher=FakeProcessLauncher(agent=ScriptedAgent()),
>     commands=FakeCommandRunner(passing=[["true"]], directories=[str(WORKTREE)]))`, where
>     `WORKTREE = REPO / ".claude/worktrees/t/task-c-00000000"`. The counting `FakeIdSource` and the title `C` make this
>     path fixed.
>   - `app = wired_app(fakes)`.
>   - `REPO` holds a `git` repository: `git init -b main`, `user.email` and `user.name` set locally, `.gitignore` with
>     `.claude/`, `unlit.toml` with `[verify]\ncommands = ["true"]`, and one commit. `git` is run with `subprocess` in
>     the test file: it is the outside world, not a fake.
>   - `monkeypatch.chdir(REPO)`, because `init` and `add` read `Path.cwd()`.
>   - Through `CliRunner().invoke(app.cli, ..., obj=app)`: `init`, then `add --title M`, then `add --title S --parent
>     <M>`, then `add --title C --parent <S>`. Each id is read from `json.loads(result.stdout)["data"]["id"]`.
> - **When:**
>   - `settled = app.runs.settle(SettleRun(REPO, card=cid, branch_prefix="t", base_branch="main",
>     isolation="none"))`. It must be `RunSettled`.
>   - Then `result = app.runs.run(StartRun(RunCard(cid, "t"), settled.root, settled.base_branch,
>     commands=settled.settings.verify, launcher=settled.launcher))`. This mirrors `unlit/cli/commands/run.py:192-235`.
> - **Then:**
>   - `isinstance(result, RunReported)`.
>   - `(result.report["status"], app.ports.runs.board.show(cid, repo_dir=REPO).status) == ("done", "done")`.
>
> The test asserts only the `Result` and a real read. It never asserts what a fake recorded (RCT 7). The landed names
> of the contract classes and fields win over the names here; where they differ, use the landed names and say so in the
> commit.
>
> ## 5. Tests
>
> | Test | File | Tier and why |
> |---|---|---|
> | `test_a_card_runs_to_done_through_the_real_workflow_store_and_board` | `tests/modules/runs/application/test_wired_card.py` (new) | integration: drives `runs` through its real controller, wired by `bootstrap/`, and asserts the `Result` and a real read (`xarch where`: integration tier, mirrors `runs/application/controller.py`) |
> | `test_a_process_answers_its_own_pid_or_the_given_one` | `tests/modules/projects/application/test_wired_edges.py` | beside `test_this_process_is_alive_by_default`, where the edge bundle's fakes are tested |
> | `test_a_passing_command_exits_zero_after_the_scripted_answers` | `tests/modules/projects/application/test_wired_edges.py` | same place; it checks that `passing` answers exit 0, that `answers` are tried first, and that an unmatched argv still raises `AssertionError` |
> | `test_a_passing_explore_answers_the_summary_and_the_briefs_suite` | `tests/modules/harness/application/test_scripted_agent.py` | where `ScriptedAgent` is tested. The brief has `## verification` `["true"]`. Assert that the result's `summary` is `EXPLORE_SUMMARY` and `verification.full_suite` is `["true"]`; a brief with no `## verification` gives `[]`. The real `exploration_output_gate` is not called here (section 3, item 5); the wired test proves it passes |
> | `test_a_passing_spec_or_plan_writes_its_document_in_cwd` | same | `cwd / spec_path` exists and the result's `path` is that path; the same for `plan` |
> | `test_a_passing_review_counts_the_commits_and_trailers_on_the_branch` | same | a real repository, one implement commit with the trailer, then a review: `commit_count == tagged_count == 1` and `porcelain == ""`. The real `review_gate` is not called here (section 3, item 5); the wired test proves it passes |
> | `test_a_review_outside_a_repository_keeps_the_generic_counts` | same | the counts are `0` and no `git` error is raised |
>
> - `tests/modules/runs/application/conftest.py` (new): an autouse fixture that calls `fresh_sandbox()`. Copy
>   `tests/modules/harness/application/conftest.py`, with "runs" in its docstring.
> - The existing test that pins the generic rule (a string is `""`) keeps its strength. The new values are phase
>   specific: they apply only to `explore.summary`, `spec`/`plan` `path` and the `review` counts. The `passing_payload`
>   docstring and `ScriptedAgent.play`'s docstring state them.
> - Each new test is first seen failing (RCT 7, plan Review Focus 2). The wired test is run before any rig fix, and its
>   first failure is noted.
> - Time (plan Task 11 Step 3): run `uv run pytest -q tests/modules/runs/application/test_wired_card.py --durations=1`
>   and write the time in the commit body. The explore step measured 0.78 to 1.03 s with an on-disk `TMPDIR` (86 SQLite
>   commits, about 0.64 s, fsync) and 0.09 s with `TMPDIR` on tmpfs; 28 `git` processes cost about 0.06 s. When the time
>   is over 0.5 s, the commit body says the cost is the store's commits on a disk temp folder, not `git`. Task 52 keeps
>   the sandbox in RAM and copies a template repository.
>
> ## 6. Error paths
>
> - When a rig gap remains, the wired run escalates or fails. The test then fails on the `(status, status)` tuple. Give
>   that assert a message with `result.report` so the escalation reason shows.
> - A review whose `git` fails raises `CalledProcessError` out of `play` (section 4.5).
> - `FakeCommandRunner` with an argv that is not scripted still raises `AssertionError` (section 4.2). A verify command
>   the test did not expect fails the test. It does not pass silently.
>
> ## 7. Out of scope
>
> - Migrating any runs test, `wired.py`, the template repository, and folding this test into Story G: these are Task 52
>   and later.
> - Any fake of `unlit`'s own code. A new `Fake*` class. Changes to `test_fakes_are_edges.py`, the profile or
>   `test_rules.py`.
> - `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/` (RCT 10).
> - Any change in `unlit/` other than the `pid` declaration of section 4.6.
> - `pytest-xdist`. Starting a real run or calling `unlit run` against the real board.
> - `ScriptedAgent` work for any phase other than `explore`, `spec`, `plan`, `review` (this card) and `implement`,
>   `resolve` (RC.10).
>
> ## 8. Files
>
> - Create: `tests/modules/runs/application/conftest.py`, `tests/modules/runs/application/test_wired_card.py`.
> - Modify: `tests/fakes/fake_processes.py`, `tests/fakes/fake_command_runner.py`, `tests/fakes/scripted_agent.py`,
>   `tests/modules/projects/application/test_wired_edges.py`, `tests/modules/harness/application/test_scripted_agent.py`,
>   `unlit/modules/runstore/application/ports/processes.py`.
> - Run `uv run xarch where` on each new file before creating it.
> - Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
> - Commit: `tests(runs): one card runs to done through the real code`. The body has the time, the section 3
>   deviations, and `Dropped:` none.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `tests/modules/runs/application/conftest.py` | create | autouse `fresh_sandbox()` for every runs integration test |
| `tests/modules/runs/application/test_wired_card.py` | create | the wired one-card run |
| `tests/fakes/fake_processes.py` | modify | `pid()` and the `pid=` keyword |
| `unlit/modules/runstore/application/ports/processes.py` | modify | declare `pid() -> int` |
| `tests/fakes/fake_command_runner.py` | modify | `passing=` keyword |
| `tests/modules/projects/application/test_wired_edges.py` | modify | tests of `pid()` and `passing=` |
| `tests/fakes/scripted_agent.py` | modify | phase values of a passing explore, spec, plan, review |
| `tests/modules/harness/application/test_scripted_agent.py` | modify | tests of those values |

Facts the engineer needs (all checked on this branch):

- The brief renders each input as `\n## <name>\n<body>\n` after `# phase:`/`# role:`
  (`unlit/modules/workflow/application/logic/prompt.py:220-221`). `## verification` is the suite as a JSON list indented
  by 2 (`prompt.py:155`); `## spec_path`, `## plan_path`, `## base_branch`, `## plan_hash` are verbatim one-liners.
  `ScriptedAgent` already has `_section(text, name)` which returns the stripped body or `None`.
- The result models (`unlit/modules/workflow/domain/results.py`): `ExploreResult(refused, reason, summary,
  verification: Verification(full_suite, typecheck, lint))`, `SpecResult(path, note)`, `PlanResult(path,
  self_reviewed, note)`, `ReviewResult(findings, unresolved_blockers, fix_summary, porcelain, commit_count,
  tagged_count, plan_hash)`.
- `exploration_output_gate` (`gates.py:234-268`) wants a summary of ≥ 60 chars not in the placeholder set and
  `verification.full_suite` equal to the provided suite. `review_gate` (`gates.py:138-168`) blocks on a non-empty
  porcelain, 0 commits, or fewer tagged than commits.
- `Lease.__enter__` (`unlit/modules/runstore/adapters/live_control.py:96`) calls `processes.pid()`.
- `with_trailer(message, digest)` (`unlit/modules/workflow/application/logic/docs_commit.py`) appends the line
  `Plan-Hash: <digest>`; RC.10's `implement` uses it.

---

### Task 1: The wired test and its sandbox fixture, seen failing

**Files:**
- Create: `tests/modules/runs/application/conftest.py`
- Create: `tests/modules/runs/application/test_wired_card.py`

**Interfaces:**
- Consumes: `tests.fakes.edges.REPO`, `fake_edges`, `wired_app`, `fresh_sandbox`; `FakeCommandRunner`;
  `FakeProcessLauncher(agent=...)`; `ScriptedAgent()`; `unlit.modules.runs.contract.RunCard, RunReported, RunSettled,
  SettleRun, StartRun`; `unlit.bootstrap.app.App`.
- Produces: nothing other tasks import. The test stays failing (and uncommitted) until Task 6.

- [ ] **Step 1: Create the sandbox fixture**

`tests/modules/runs/application/conftest.py`:

```python
"""Every test of `runs`' integration tier starts in an empty sandbox."""
import pytest

from tests.fakes.edges import fresh_sandbox


@pytest.fixture(autouse=True)
def _empty_sandbox() -> None:
    fresh_sandbox()
```

- [ ] **Step 2: Write the wired test**

`tests/modules/runs/application/test_wired_card.py`:

```python
"""One card runs from `worktree` to `mark_done` through the real `runs`, `workflow`, `runstore`, `harness` and `board`
code, wired by `bootstrap/`, over the edge fakes, with real `git` in a sandbox repository."""
import json
import subprocess

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import REPO, fake_edges, wired_app
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.scripted_agent import ScriptedAgent
from unlit.bootstrap.app import App
from unlit.modules.runs.contract import RunCard, RunReported, RunSettled, SettleRun, StartRun

WORKTREE = REPO / ".claude/worktrees/t/task-c-00000000"
GIT_ENV = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}


def _git(*args: str) -> None:
    subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True, text=True)


def _repository(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in GIT_ENV.items():
        monkeypatch.setenv(key, value)
    REPO.mkdir()
    _git("init", "-q", "-b", "main")
    _git("config", "user.email", "tester@example.invalid")
    _git("config", "user.name", "Tester")
    (REPO / ".gitignore").write_text(".claude/\n", encoding="utf-8")
    (REPO / "unlit.toml").write_text('[verify]\ncommands = ["true"]\n', encoding="utf-8")
    _git("add", "--all")
    _git("commit", "-q", "-m", "first")
    monkeypatch.chdir(REPO)


def _added(app: App, *args: str) -> str:
    result = CliRunner().invoke(app.cli, list(args), obj=app)
    assert result.exit_code == 0, result.stdout
    return json.loads(result.stdout)["data"]["id"]


def test_a_card_runs_to_done_through_the_real_workflow_store_and_board(monkeypatch: pytest.MonkeyPatch) -> None:
    _repository(monkeypatch)
    fakes = fake_edges(
        real_git=True,
        launcher=FakeProcessLauncher(agent=ScriptedAgent()),
        commands=FakeCommandRunner(passing=[["true"]], directories=[str(WORKTREE)]),
    )
    app = wired_app(fakes)
    initialised = CliRunner().invoke(app.cli, ["init"], obj=app)
    assert initialised.exit_code == 0, initialised.stdout
    milestone = _added(app, "add", "--title", "M")
    story = _added(app, "add", "--title", "S", "--parent", milestone)
    card = _added(app, "add", "--title", "C", "--parent", story)

    settled = app.runs.settle(SettleRun(REPO, card=card, branch_prefix="t", base_branch="main", isolation="none"))
    assert isinstance(settled, RunSettled), settled
    result = app.runs.run(StartRun(
        RunCard(card, "t"), settled.root, settled.base_branch, commands=settled.settings.verify,
        launcher=settled.launcher,
    ))

    assert isinstance(result, RunReported), result
    assert (result.report["status"], app.ports.runs.board.show(card, repo_dir=REPO).status) == ("done", "done"), (
        f"{result.report}"
    )
```

`GIT_ENV` keeps the user's global and system `git` config (hooks, signing) out of the sandbox repository; the local
`user.email`/`user.name` are what every commit (the test's, `docs_commit`'s, the agent's) uses.

- [ ] **Step 3: Run it before any rig fix and note the first failure**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired_card.py`
Expected: FAIL with `TypeError: FakeCommandRunner.__init__() got an unexpected keyword argument 'passing'`.
To see the first gap *in the run itself*, also run it once with the runner line temporarily read as
`commands=FakeCommandRunner(directories=[str(WORKTREE)])` — expected:
`AttributeError: 'FakeProcesses' object has no attribute 'pid'` (from `live_control.py:96`). Put the line back.
Write both messages down; they go in the Task 6 commit body ("first failure").

- [ ] **Step 4: Confirm the fixture does not disturb the existing runs tests**

Run: `timeout 600 uv run pytest -q tests/modules/runs --deselect tests/modules/runs/application/test_wired_card.py`
Expected: PASS (the fixture only empties the sandbox; checked on this branch).

Do not commit: the wired test is red until Task 6. Later tasks commit only their own files.

---

### Task 2: Edge fakes — `FakeProcesses.pid`, the port's `pid`, `FakeCommandRunner(passing=...)`

**Files:**
- Modify: `tests/fakes/fake_processes.py` (whole file, 17 lines)
- Modify: `unlit/modules/runstore/application/ports/processes.py` (whole file, 11 lines)
- Modify: `tests/fakes/fake_command_runner.py` (whole file, 42 lines)
- Test: `tests/modules/projects/application/test_wired_edges.py` (append after line 171)

**Interfaces:**
- Produces: `FakeProcesses(host: str, alive: Mapping[int, bool] | None = None, *, pid: int | None = None)` with
  `pid() -> int`; `Processes.pid() -> int` on the runstore port;
  `FakeCommandRunner(answers=(), *, passing: Iterable[Sequence[str]] = (), directories=(), unresolvable=())` with a
  `passing: list[list[str]]` attribute.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/projects/application/test_wired_edges.py` (the imports `os`, `pytest`, `HERE`, `fake_edges`,
`FakeProcesses`, `FakeCommandRunner` are already at the top of the file):

```python


def test_a_process_answers_its_own_pid_or_the_given_one():
    assert (fake_edges().processes.pid(), FakeProcesses(HERE).pid(), FakeProcesses(HERE, pid=4242).pid()) == (
        os.getpid(), os.getpid(), 4242
    )


def test_a_passing_command_exits_zero_after_the_scripted_answers():
    runner = FakeCommandRunner([(["pytest"], RuntimeError("red"))], passing=[["pytest"], ["true"]])

    passed = runner.run(["sh", "-c", "true"], "/w", None)

    assert (passed.exit_code, passed.stdout, passed.stderr) == (0, "", "")
    with pytest.raises(RuntimeError, match="red"):
        runner.run(["pytest", "-q"], "/w", None)
    with pytest.raises(AssertionError, match="ruff"):
        runner.run(["ruff", "check"], "/w", None)
    assert [argv for argv, _, _ in runner.calls] == [["sh", "-c", "true"], ["pytest", "-q"], ["ruff", "check"]]
```

The answer is an exception, not a `CommandResult`, so the test imports nothing from `workflow.domain`; `["pytest"]`
being in both `answers` and `passing` proves `answers` are tried first.

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 120 uv run pytest -q tests/modules/projects/application/test_wired_edges.py -k "pid or passing_command"`
Expected: FAIL — `AttributeError: 'FakeProcesses' object has no attribute 'pid'` and
`TypeError: ... unexpected keyword argument 'passing'`.

- [ ] **Step 3: Implement `FakeProcesses.pid`**

Replace `tests/fakes/fake_processes.py` with:

```python
import os
from collections.abc import Mapping


class FakeProcesses:
    """`Processes` of a machine named `host`: `alive` answers only for the pids in `alive` and raises `KeyError` for any
    other, so a probe nobody expected fails the test. Without `alive`, the only pid it knows is this process's, alive.
    `pid()` is `pid` when given, else this process's pid."""

    def __init__(self, host: str, alive: Mapping[int, bool] | None = None, *, pid: int | None = None) -> None:
        self._host = host
        self._alive = dict(alive) if alive is not None else {os.getpid(): True}
        self._pid = pid

    def host(self) -> str:
        return self._host

    def alive(self, pid: int) -> bool:
        return self._alive[pid]

    def pid(self) -> int:
        return os.getpid() if self._pid is None else self._pid
```

- [ ] **Step 4: Declare `pid` on the runstore port**

Replace `unlit/modules/runstore/application/ports/processes.py` with:

```python
from typing import Protocol


class Processes(Protocol):
    def host(self) -> str:
        """This machine's host name."""
        ...

    def alive(self, pid: int) -> bool:
        """Whether process `pid` exists on this machine."""
        ...

    def pid(self) -> int:
        """This process's pid."""
        ...
```

`LocalProcesses.pid` (`unlit/infra/processes.py:12`) already exists, so production does not change and
`docs/project/engine-deviations.md` does not change. (`xarch check --strict` accepts this; checked. If it ever refuses,
revert this step only, keep Step 3, and name the refusal in the Task 6 commit body.)

- [ ] **Step 5: Implement `FakeCommandRunner(passing=...)`**

Replace `tests/fakes/fake_command_runner.py` with:

```python
from collections.abc import Iterable, Mapping, Sequence

from unlit.modules.workflow.domain.command_result import CommandResult


class FakeCommandRunner:
    """`CommandRunner` over scripted `answers`, each a `(when, answer)` pair, then `passing`, each a `when`: `run`
    appends `(argv copy, cwd, env copy or None)` to `calls`, then answers with the first pair of `answers` whose every
    `when` token is an element of `argv`, raising the answer when it is an exception; else, by the same rule, the first
    `when` of `passing` answers `CommandResult(0, "", "")`; no match raises `AssertionError` naming the argv.
    `is_directory(path)` is `path in directories`; `resolves(program, cwd)` appends `(program, cwd)` to `resolved` and
    is `program not in unresolvable`."""

    def __init__(
        self,
        answers: Iterable[tuple[Sequence[str], CommandResult | BaseException]] = (),
        *,
        passing: Iterable[Sequence[str]] = (),
        directories: Iterable[str] = (),
        unresolvable: Iterable[str] = (),
    ) -> None:
        self.answers = [(list(when), answer) for when, answer in answers]
        self.passing = [list(when) for when in passing]
        self.directories = set(directories)
        self.unresolvable = set(unresolvable)
        self.calls: list[tuple[list[str], str, dict[str, str] | None]] = []
        self.resolved: list[tuple[str, str]] = []

    def is_directory(self, path: str) -> bool:
        return path in self.directories

    def resolves(self, program: str, cwd: str) -> bool:
        self.resolved.append((program, cwd))
        return program not in self.unresolvable

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        self.calls.append((list(argv), cwd, None if env is None else dict(env)))
        for when, answer in self.answers:
            if all(token in argv for token in when):
                if isinstance(answer, BaseException):
                    raise answer
                return answer
        for when in self.passing:
            if all(token in argv for token in when):
                return CommandResult(0, "", "")
        raise AssertionError(f"no scripted answer for {argv!r}")
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/projects tests/modules/runstore tests/modules/workflow`
Expected: PASS.

- [ ] **Step 7: Run the wired test and note how far it gets**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired_card.py`
Expected: FAIL with status `escalated`, `failed_phase: explore`, detail
`phase 'explore' gate 'exploration_output_gate' failed: detail=exploration summary is implausibly short/placeholder ...`.

- [ ] **Step 8: Commit**

```bash
uv run ruff check && uv run xarch check --strict
git add tests/fakes/fake_processes.py tests/fakes/fake_command_runner.py \
  unlit/modules/runstore/application/ports/processes.py tests/modules/projects/application/test_wired_edges.py
git commit -m "tests: the process fake answers its pid and the command fake passes scripted commands

Plan-Hash: <plan hash>"
```

(`<plan hash>` is the 8-hex value from Global Constraints.)

---

### Task 3: `ScriptedAgent` — a passing `explore` answers a real summary and the brief's suite

**Files:**
- Modify: `tests/fakes/scripted_agent.py` (constants near line 22; `play` body lines 118-125 and its docstring lines
  90-108; new helpers after `_work`, line 152)
- Test: `tests/modules/harness/application/test_scripted_agent.py` (import at line 11; append after line 430)

**Interfaces:**
- Produces: `EXPLORE_SUMMARY: str` (module constant, ≥ 60 chars);
  `_computed(phase: str, text: str, cwd: Path, payload: Mapping[str, Any]) -> dict[str, Any]` (Tasks 4 and 5 add
  branches to it); `_explored(text: str, payload: Mapping[str, Any]) -> dict[str, Any]`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/harness/application/test_scripted_agent.py`, replace line 11:

```python
from tests.fakes.scripted_agent import AgentLaunch, Answers, Ends, Garbles, Passes, ScriptedAgent, both_sides
```

with:

```python
from tests.fakes.scripted_agent import (
    EXPLORE_SUMMARY,
    AgentLaunch,
    Answers,
    Ends,
    Garbles,
    Passes,
    ScriptedAgent,
    both_sides,
)
```

Append at the end of the file:

```python


EXPLORE_SCHEMA = {
    "$defs": REFS_SCHEMA["$defs"],
    "properties": {
        "refused": {"title": "Refused", "type": "boolean"},
        "reason": {"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Reason"},
        "summary": {"title": "Summary", "type": "string"},
        "verification": {"$ref": "#/$defs/Verification"},
    },
    "required": ["refused", "reason", "summary", "verification"],
    "title": "ExploreResult",
    "type": "object",
}


def _explore(name: str = "explore", **sections: str) -> tuple[list[str], Path, Path]:
    return _brief("explore", "explorer", name=name, schema=EXPLORE_SCHEMA, sections=sections)


def test_a_passing_explore_answers_the_summary_and_the_briefs_suite() -> None:
    argv, _, result = _explore(verification=json.dumps(["true"], indent=2))
    bare_argv, _, bare_result = _explore("bare")
    agent = ScriptedAgent()

    agent.play(argv, CWD, LOG)
    agent.play(bare_argv, CWD, LOG)

    written = _read(result)
    assert (written["summary"], written["verification"]["full_suite"]) == (EXPLORE_SUMMARY, ["true"])
    assert (written["refused"], written["reason"]) == (False, None)
    assert _read(bare_result)["verification"]["full_suite"] == []


def test_an_explore_answer_overrides_the_computed_summary_and_suite() -> None:
    argv, _, result = _explore(verification=json.dumps(["true"], indent=2))
    suite = {"full_suite": ["make check"], "typecheck": ""}

    ScriptedAgent({"explore": [Answers({"summary": "short", "verification": suite})]}).play(argv, CWD, LOG)

    assert (_read(result)["summary"], _read(result)["verification"]) == ("short", suite)
```

These tests do not call `exploration_output_gate` and do not copy its rule (spec section 3, item 5); the wired test
proves the gate passes. The existing `test_a_schema_with_refs_and_nullables_is_filled` (explore, no `summary` key, no
`## verification`) must keep passing unchanged: it pins that a key the schema lacks is never added.

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 120 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: ERROR at collection — `ImportError: cannot import name 'EXPLORE_SUMMARY'`.

- [ ] **Step 3: Add the constant**

In `tests/fakes/scripted_agent.py`, after the `IMPLEMENT_SUBJECT` constant and its docstring (lines 22-23), insert:

```python

EXPLORE_SUMMARY = (
    "The scripted explorer read the card, the repository and its suite, and found nothing that blocks the work."
)
"""The `summary` of a passing `explore`: long enough, and no placeholder, for the exploration gate."""
```

- [ ] **Step 4: Compute the phase values in `play`**

In `ScriptedAgent.play`, replace:

```python
        else:
            if isinstance(chosen, Answers):
                content, verb = json.dumps(_answered(passing_payload(schema), chosen.fields, phase)), "answers"
            else:
                content, verb = json.dumps(passing_payload(schema)), "passes"
            _work(phase, text, cwd, launch + 1)
```

with:

```python
        else:
            fields = chosen.fields if isinstance(chosen, Answers) else {}
            payload = _answered(passing_payload(schema), fields, phase)
            _work(phase, text, cwd, launch + 1)
            computed = _computed(phase, text, cwd, payload)
            content = json.dumps({**payload, **{key: value for key, value in computed.items() if key not in fields}})
            verb = "answers" if isinstance(chosen, Answers) else "passes"
```

`_answered` still runs before `_work`, so an `Answers` key the schema lacks still raises `KeyError` before any work,
and a field the test names always wins over a computed value.

After the `_work` function (it ends at `_resolve(text, cwd)`, line 152), insert:

```python


def _computed(phase: str, text: str, cwd: Path, payload: Mapping[str, Any]) -> dict[str, Any]:
    """The phase-specific fields of a passing result; only keys `payload` already has."""
    if phase == "explore":
        return _explored(text, payload)
    return {}


def _explored(text: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    """`summary` as `EXPLORE_SUMMARY` and `verification.full_suite` as the brief's `## verification` list, `[]` without
    one."""
    computed: dict[str, Any] = {}
    if "summary" in payload:
        computed["summary"] = EXPLORE_SUMMARY
    verification = payload.get("verification")
    if isinstance(verification, Mapping) and "full_suite" in verification:
        listed = _section(text, "verification")
        computed["verification"] = {**verification, "full_suite": json.loads(listed) if listed else []}
    return computed
```

- [ ] **Step 5: State it in `play`'s docstring**

In `ScriptedAgent.play`'s docstring, after the paragraph that ends
`` and no `stdout_path` line are written. A `cwd` outside a work tree, or missing, gets no work. ``, insert (inside the
docstring, before the closing `"""`):

```text

        A `Passes` or `Answers` result is the passing payload with these phase values, each only when the schema has
        its top-level key, and each replaced by an `Answers` field of the same key: an `explore`'s `summary` is
        `EXPLORE_SUMMARY` and its `verification.full_suite` the JSON list of the brief's `## verification` (`[]` when
        the section is missing or empty).
```

And replace the `Passes` class docstring with:

```python
    """Write the passing payload of the brief's schema, with the phase's own values (see `ScriptedAgent.play`), and exit
    0; in a `cwd` that is a `git` work tree an `implement` first commits its work and a `resolve` first finishes the
    merge."""
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 120 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: PASS (all old tests too).

- [ ] **Step 7: Run the wired test and note how far it gets**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired_card.py`
Expected: FAIL, escalated past `explore` (at `mark_validated` with `FileNotFoundError` for the spec, or earlier at a
gate of a later phase). Note the phase and detail.

- [ ] **Step 8: Commit**

```bash
uv run ruff check && uv run xarch check --strict
git add tests/fakes/scripted_agent.py tests/modules/harness/application/test_scripted_agent.py
git commit -m "tests: a passing explore answers a real summary and the brief's suite

Plan-Hash: <plan hash>"
```

---

### Task 4: `ScriptedAgent` — a passing `spec` or `plan` writes its document

**Files:**
- Modify: `tests/fakes/scripted_agent.py` (module docstring lines 1-2; `_computed`; new `_documented`; `play`
  docstring)
- Test: `tests/modules/harness/application/test_scripted_agent.py` (append)

**Interfaces:**
- Consumes: `_computed` from Task 3; the existing `_section`.
- Produces: `_documented(phase: str, text: str, cwd: Path, payload: Mapping[str, Any]) -> dict[str, Any]`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/harness/application/test_scripted_agent.py`:

```python


DOCUMENT_SCHEMA = {
    "properties": {
        "path": {"title": "Path", "type": "string"},
        "note": {"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Note"},
    },
    "required": ["path", "note"],
    "title": "SpecResult",
    "type": "object",
}


def test_a_passing_spec_or_plan_writes_its_document_in_cwd() -> None:
    spec_argv, _, spec_result = _brief("spec", "author", name="spec", schema=DOCUMENT_SCHEMA)
    plan_argv, _, plan_result = _brief("plan", "planner", name="plan", schema=DOCUMENT_SCHEMA,
                                       sections={"plan_path": "docs/plans/the-plan.md"})
    agent = ScriptedAgent()

    agent.play(spec_argv, CWD, LOG)
    agent.play(plan_argv, CWD, LOG)

    assert ((CWD / "docs/spec.md").is_file(), _read(spec_result)["path"]) == (True, "docs/spec.md")
    assert ((CWD / "docs/plans/the-plan.md").is_file(), _read(plan_result)["path"]) == (True, "docs/plans/the-plan.md")


def test_a_plan_without_a_plan_path_writes_no_document() -> None:
    argv, _, result = _brief("plan", "planner", name="plan", schema=DOCUMENT_SCHEMA, sections={"plan_path": ""})

    ScriptedAgent().play(argv, CWD, LOG)

    assert (_read(result)["path"], (CWD / "docs/plans").exists()) == ("", False)
```

`_brief` always writes `## spec_path\ndocs/spec.md` in the head, which is the spec's path here. `CWD`
(`SANDBOX / "worktree"`) does not exist: the document's folders are made, and it is not a `git` work tree, which proves
the document is written either way.

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 120 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py -k "document"`
Expected: FAIL — `assert (False, '') == (True, 'docs/spec.md')`.

- [ ] **Step 3: Implement**

In `tests/fakes/scripted_agent.py`, in `_computed`, after the `explore` branch add:

```python
    if phase in ("spec", "plan"):
        return _documented(phase, text, cwd, payload)
```

so `_computed` reads:

```python
def _computed(phase: str, text: str, cwd: Path, payload: Mapping[str, Any]) -> dict[str, Any]:
    """The phase-specific fields of a passing result; only keys `payload` already has."""
    if phase == "explore":
        return _explored(text, payload)
    if phase in ("spec", "plan"):
        return _documented(phase, text, cwd, payload)
    return {}
```

After `_explored`, insert:

```python


def _documented(phase: str, text: str, cwd: Path, payload: Mapping[str, Any]) -> dict[str, Any]:
    """Write the document the brief's `## <phase>_path` names under `cwd`, and answer it as `path`; nothing without
    one."""
    relative = _section(text, f"{phase}_path")
    if not relative:
        return {}
    document = cwd / relative
    document.parent.mkdir(parents=True, exist_ok=True)
    document.write_text(f"The scripted {phase} at {relative}.\n", encoding="utf-8")
    return {"path": relative} if "path" in payload else {}
```

- [ ] **Step 4: State it in the docstrings**

Replace the module docstring (lines 1-2) with:

```python
"""The agent a launch plays in the test's own process: it reads the brief its `argv` names, does a passing `implement`'s
or `resolve`'s work with real `git` when its `cwd` is a `git` work tree, writes a passing `spec`'s or `plan`'s
document, and writes a result."""
```

In `play`'s docstring, replace the sentence
`` (`[]` when\n        the section is missing or empty). `` at the end of the paragraph Task 3 added with:

```text
(`[]` when
        the section is missing or empty). A `spec` or a `plan` writes one line naming the phase and the path at
        `cwd / <## spec_path>` or `cwd / <## plan_path>` (its folders made, an old file replaced, nothing committed) and
        answers that relative path as `path`; with the section missing or empty it writes nothing.
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 120 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: PASS.

- [ ] **Step 6: Run the wired test and note how far it gets**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired_card.py`
Expected: FAIL, escalated at `review` (the `review_gate` sees `commit_count` 0: "no commits"). Note the detail.

- [ ] **Step 7: Commit**

```bash
uv run ruff check && uv run xarch check --strict
git add tests/fakes/scripted_agent.py tests/modules/harness/application/test_scripted_agent.py
git commit -m "tests: a passing spec or plan writes its document in the agent's folder

Plan-Hash: <plan hash>"
```

---

### Task 5: `ScriptedAgent` — a passing `review` counts the branch

**Files:**
- Modify: `tests/fakes/scripted_agent.py` (`_computed`; new `_reviewed`, `_output`; docstrings of `ScriptedAgent`,
  `play`, `passing_payload`)
- Test: `tests/modules/harness/application/test_scripted_agent.py` (append)

**Interfaces:**
- Consumes: `_computed` (Tasks 3-4); existing `_in_work_tree(cwd)`, `_section`.
- Produces: `_reviewed(text: str, cwd: Path, payload: Mapping[str, Any]) -> dict[str, Any]`,
  `_output(cwd: Path, *args: str) -> str`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/harness/application/test_scripted_agent.py` (`_repo`, `_git`, `_implement`, `BRANCH`, `HASH`,
`REPO` are already defined in the file):

```python


REVIEW_SCHEMA = {
    "properties": {
        "findings": {"items": {"type": "string"}, "title": "Findings", "type": "array"},
        "unresolved_blockers": {"items": {"type": "string"}, "title": "Unresolved Blockers", "type": "array"},
        "fix_summary": {"title": "Fix Summary", "type": "string"},
        "porcelain": {"title": "Porcelain", "type": "string"},
        "commit_count": {"title": "Commit Count", "type": "integer"},
        "tagged_count": {"title": "Tagged Count", "type": "integer"},
        "plan_hash": {"title": "Plan Hash", "type": "string"},
    },
    "required": ["findings", "unresolved_blockers", "fix_summary", "porcelain", "commit_count", "tagged_count",
                 "plan_hash"],
    "title": "ReviewResult",
    "type": "object",
}


def _review(name: str = "review", **sections: str) -> tuple[list[str], Path, Path]:
    return _brief("review", "reviewer", name=name, schema=REVIEW_SCHEMA, sections=sections)


def _branch_with_an_implement(monkeypatch: pytest.MonkeyPatch, **sections: str) -> None:
    _repo(monkeypatch)
    _git("switch", "-q", "-c", BRANCH)
    argv, _, _ = _implement(branch=BRANCH, **sections)
    ScriptedAgent().play(argv, REPO, LOG)


def test_a_passing_review_counts_the_commits_and_trailers_on_the_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    _branch_with_an_implement(monkeypatch, plan_hash=HASH)
    argv, _, result = _review(base_branch="main", plan_hash=HASH)

    ScriptedAgent().play(argv, REPO, LOG)

    written = _read(result)
    assert (written["commit_count"], written["tagged_count"], written["porcelain"], written["plan_hash"]) == (
        1, 1, "", HASH
    )


def test_a_review_counts_only_the_commits_that_carry_the_plan_hash(monkeypatch: pytest.MonkeyPatch) -> None:
    _branch_with_an_implement(monkeypatch)
    (REPO / "left.txt").write_text("not staged\n", encoding="utf-8")
    argv, _, result = _review(base_branch="main", plan_hash=HASH)

    ScriptedAgent().play(argv, REPO, LOG)

    written = _read(result)
    assert (written["commit_count"], written["tagged_count"], written["porcelain"]) == (1, 0, "?? left.txt")


def test_a_review_answer_overrides_the_computed_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    _branch_with_an_implement(monkeypatch, plan_hash=HASH)
    argv, _, result = _review(base_branch="main", plan_hash=HASH)

    ScriptedAgent({"review": [Answers({"tagged_count": 0})]}).play(argv, REPO, LOG)

    assert (_read(result)["commit_count"], _read(result)["tagged_count"]) == (1, 0)


def test_a_review_outside_a_repository_keeps_the_generic_counts() -> None:
    argv, _, result = _review(base_branch="main", plan_hash=HASH)

    ScriptedAgent().play(argv, CWD, LOG)

    written = _read(result)
    assert (written["commit_count"], written["tagged_count"], written["porcelain"], written["plan_hash"]) == (
        0, 0, "", ""
    )


def test_a_review_whose_git_fails_raises_and_writes_no_result(monkeypatch: pytest.MonkeyPatch) -> None:
    _branch_with_an_implement(monkeypatch, plan_hash=HASH)
    LOG.unlink()
    argv, _, result = _review(base_branch="no-such-branch", plan_hash=HASH)

    with pytest.raises(subprocess.CalledProcessError):
        ScriptedAgent().play(argv, REPO, LOG)

    assert (result.exists(), LOG.exists()) == (False, False)
```

None of these call `review_gate` or copy its rule (spec section 3, item 5). `LOG.unlink()` removes the line the setup
`implement` wrote, so the last assert sees only what the failing review did.

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 120 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py -k review`
Expected: FAIL — counts `(0, 0, '', '')` where `(1, 1, '', 'ab12cd34')` is expected, and
`DID NOT RAISE <class 'subprocess.CalledProcessError'>`; the "outside a repository" test already passes (it pins the
generic rule).

- [ ] **Step 3: Implement**

In `tests/fakes/scripted_agent.py`, make `_computed` read:

```python
def _computed(phase: str, text: str, cwd: Path, payload: Mapping[str, Any]) -> dict[str, Any]:
    """The phase-specific fields of a passing result; only keys `payload` already has."""
    if phase == "explore":
        return _explored(text, payload)
    if phase in ("spec", "plan"):
        return _documented(phase, text, cwd, payload)
    if phase == "review" and _in_work_tree(cwd):
        return _reviewed(text, cwd, payload)
    return {}
```

After `_documented`, insert:

```python


def _reviewed(text: str, cwd: Path, payload: Mapping[str, Any]) -> dict[str, Any]:
    """The branch's commits over `## base_branch`, those carrying `Plan-Hash: <## plan_hash>`, the stripped porcelain,
    and `plan_hash`, each only when `payload` has its key."""
    base = _section(text, "base_branch") or ""
    digest = _section(text, "plan_hash") or ""
    shas = _output(cwd, "rev-list", f"{base}..HEAD").split()
    trailer = f"Plan-Hash: {digest}"
    tagged = [sha for sha in shas if trailer in _output(cwd, "log", "-1", "--format=%B", sha).splitlines()]
    found = {"commit_count": len(shas), "tagged_count": len(tagged),
             "porcelain": _output(cwd, "status", "--porcelain").strip(), "plan_hash": digest}
    return {key: value for key, value in found.items() if key in payload}


def _output(cwd: Path, *args: str) -> str:
    """The stdout of `git -C <cwd> <args>`; a non-zero exit raises `subprocess.CalledProcessError`."""
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True).stdout
```

`_computed` runs before the result file and the stdout line are written, so a failing `git` here leaves both
unwritten.

- [ ] **Step 4: State it in the docstrings**

In `play`'s docstring, replace the end of the paragraph Task 4 left
(`` answers that relative path as `path`; with the section missing or empty it writes nothing. ``) with:

```text
answers that relative path as `path`; with the section missing or empty it writes nothing. A `review` whose
        `cwd` is inside a `git` work tree answers `commit_count`, the commits of `git rev-list <## base_branch>..HEAD`,
        `tagged_count`, those of them whose message has the line `Plan-Hash: <## plan_hash>`, `porcelain`, the stripped
        `git status --porcelain`, and `plan_hash`, the brief's `## plan_hash`; outside a work tree it keeps the generic
        payload. A review's `git` command that fails raises `subprocess.CalledProcessError`, and then no result file and
        no `stdout_path` line are written.
```

In the `ScriptedAgent` class docstring, replace `` `git`, under the process environment as it is.\n    """ `` with:

```text
`git`, under the process environment as it is. A passing `explore`, `spec`, `plan` or `review` answers that
    phase's own values (see `play`).
    """
```

In `passing_payload`'s docstring, replace `` filled by the same rules. Any other shape raises `ValueError` naming the property.\n    """ ``
with:

```text
filled by the same rules. Any other shape raises `ValueError` naming the property. These are the generic values;
    `ScriptedAgent.play` sets the phase values of a passing `explore`, `spec`, `plan` and `review` over them.
    """
```

The existing tests that pin the generic rule (a string is `""`, e.g. `test_a_launch_writes_a_result_that_fits_the_briefs_schema`
and `test_a_schema_with_refs_and_nullables_is_filled`) are not changed and keep their strength.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 120 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
uv run ruff check && uv run xarch check --strict
git add tests/fakes/scripted_agent.py tests/modules/harness/application/test_scripted_agent.py
git commit -m "tests: a passing review counts the commits and trailers on the branch

Plan-Hash: <plan hash>"
```

---

### Task 6: The card runs to done — time it, gate it, commit it

**Files:**
- Commit: `tests/modules/runs/application/conftest.py`, `tests/modules/runs/application/test_wired_card.py` (from
  Task 1)

**Interfaces:**
- Consumes: everything above.

- [ ] **Step 1: Run the wired test**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_wired_card.py --durations=1`
Expected: PASS. Write down the `call` time. (Measured while planning: 0.92-0.94 s with `TMPDIR` on disk; about 0.1 s
with it on tmpfs.) If it fails, the assertion message prints `result.report`: its `failed_phase` and `detail` name the
gap. Fix it in the edge fake or `ScriptedAgent` with its own test, never in `unlit/` and never with a fake of own code.

- [ ] **Step 2: Run the three gates**

```bash
timeout 900 uv run pytest -q --durations=5
uv run ruff check
uv run xarch check --strict
```

Expected: all green. Name any new test over 1 s in the commit body (the wired test is the only candidate; on a disk
`TMPDIR` it is just under 1 s).

- [ ] **Step 3: Commit**

```bash
git add tests/modules/runs/application/conftest.py tests/modules/runs/application/test_wired_card.py
git commit -F - <<'EOF'
tests(runs): one card runs to done through the real code

A task card runs from worktree to mark_done through the real runs, workflow,
runstore, harness and board code, wired by build_app, over the edge fakes and
real git in a sandbox repository; the report and a real board read are done.

First failure before any rig fix: <the Task 1 Step 3 message>.

Time: <measured> s (pytest --durations=1). <When over 0.5 s:> The cost is the
run store's SQLite commits on a disk temp folder (fsync), not git: the same
test takes about 0.1 s with TMPDIR on tmpfs. Task 52 keeps the sandbox in RAM
and copies a template repository.

Where the code and the plan disagree (the code wins):
1. Seeding through app.board / app.projects is refused by xarch in a runs
   integration test; the test seeds through the real CLI (CliRunner).
2. The card's status is read through the runs port
   app.ports.runs.board.show(card, repo_dir=REPO).status.
3. CommandResult (workflow domain) cannot be imported in a runs test, so
   FakeCommandRunner gains passing=, answered with exit 0.
4. The card is a subtask: the test adds a milestone, a story, then the card.
5. A harness test cannot call the workflow gates; the ScriptedAgent tests
   assert the values the agent writes, and the wired run proves
   exploration_output_gate and review_gate pass.

The runstore Processes port now declares pid(), which Lease already calls.

Dropped: none

Plan-Hash: <plan hash>
EOF
```

Fill the three `<...>` placeholders with the measured values before running the command (they are values the run
produces, not design decisions).

---

## Self-review (done while planning)

- **Spec coverage.** 4.1 → Task 2 Step 3; 4.2 → Task 2 Step 5; 4.3 → Task 3; 4.4 → Task 4; 4.5 → Task 5; 4.6 →
  Task 2 Step 4; 4.7 → Task 1 + Task 6; section 5 table: every named test is in a task
  (`test_a_card_runs_to_done_…` T1, `test_a_process_answers_…` and `test_a_passing_command_exits_zero_…` T2,
  `test_a_passing_explore_…` T3, `test_a_passing_spec_or_plan_…` T4, `test_a_passing_review_counts_…` and
  `test_a_review_outside_a_repository_…` T5); conftest → T1; first failure noted → T1 Step 3; time → T6; commit body →
  T6; section 6 error paths → the `f"{result.report}"` message (T1), the review `CalledProcessError` test (T5), the
  unmatched-argv `AssertionError` (T2).
- **Verified on this branch.** The whole plan was applied in a scratch pass: the wired test passed in 0.92 s; the
  harness, projects, runs and runstore tests passed; `ruff check` and `xarch check --strict` were clean (the port's
  `pid` is accepted). The scratch pass was reverted before this plan was written.
- **Type consistency.** `_computed`, `_explored`, `_documented`, `_reviewed`, `_output` keep one signature across
  Tasks 3-5; `EXPLORE_SUMMARY`, `FakeCommandRunner.passing`, `FakeProcesses(..., *, pid=None)` are named the same
  everywhere.
- **Placeholders.** The only `<...>` left are the measured time, the first-failure message and the plan hash, which
  the run produces.
<!-- task-pipeline: validated -->
