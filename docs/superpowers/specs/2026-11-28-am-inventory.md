# agent-manager (`am`) inventory, for porting

Source: `/home/mtts/Code/agent-manager` (package `agent_manager`, v0.2.0). Method: file lists, `wc -l`, an AST import scan, regex scans for I/O primitives, module docstrings, signatures. Not every file was read. The purity flags in section 2 come from a regex scan, so a flag can come from a docstring mention. `?` marks a flag I did not confirm by reading code. Numbers are line counts unless stated.

Sizes: `src/agent_manager` 24,677 lines in 66 `.py` files (59 modules plus 7 `__init__.py`), plus 29 non-Python data files under `roles/bundles/`. Tests: 101,416 lines in 109 `test_*.py` files and 4,030 `def test_` functions (static count; parametrization multiplies it).

---
## 1. Dependencies and packaging (`pyproject.toml`, 66 lines)

- Build: hatchling (`[tool.hatch.build.targets.wheel] packages = ["src/agent_manager"]`). The `roles/bundles/**` data files ride along as package data. No explicit include rule was found.
- `requires-python = ">=3.12"`.
- Runtime deps (4): `typer>=0.27.2`, `pydantic>=2.9`, `pygents>=0.7.0` (agent loop, confined to `runtime/`), `grafo>=0.3.6` (DAG scheduling, used only in `orchestrate.py`). Everything else is stdlib (`sqlite3`, `fcntl`, `subprocess`, `tomllib`, `zoneinfo`, `asyncio`). External binaries: `brd`, `git`, `claude`, optionally `bwrap`/`unshare`.
- Dev group: `pytest>=9.1.1`, `pytest-asyncio>=1.4.0`. `uv.lock` is present.
- Entry point: `[project.scripts] am = "agent_manager.cli:entry"`.
- Pytest config (`[tool.pytest.ini_options]`): `testpaths=["tests"]`, `asyncio_mode="auto"`, `pythonpath=["tests"]`. `addopts = --import-mode=importlib -m "not brd and not e2e_fake and not soak and not e2e" --durations=15 --durations-min=0.5`. Importlib mode is needed because `tests/steps/test_integrate.py` and `tests/e2e/test_integrate.py` share a basename.
- Markers: `e2e`, `git`, `brd`, `e2e_fake`, `soak`, `real_base_branch` (opts out of the autouse stub of `cli.resolve_base_branch`), `pins_fake_board` (exempts a brd test from the brd/fake_board mismatch guard).
- Tier selection: the default run is unit plus git. A `-m` on the command line replaces the addopts `-m`, so `-m brd`, `-m e2e_fake`, `-m soak`, `-m e2e` select the opt-in tiers. A bare path with `e2e` is still deselected, so pass `-m e2e` too.
- Verification command (CLAUDE.md): `uv run pytest`. No lint or typecheck command exists. Other repo docs: `CLAUDE.md` and `AGENTS.md` (73 lines each, identical), `README.md` (1,261 lines, pinned by `tests/test_readme.py`).

---
## 2. Module map and import layers

Imports below are internal only (`agent_manager.` omitted). "L" is the layer from `docs/standards/architecture.md` §3.1 (target layering). The doc says the only §4.1 violations today are `orchestrate -> cli` (module level), `runs -> integration` (function-local) and `workflow.task -> dispatch` (for `DEFAULT_TIMEOUT`).

I/O flags: SQL = sqlite3, FS = file system, GIT = runs git, BRD = runs/depends on `brd`, HARN = harness process, CLK = wall clock, ENV = environment, SIG = signals, THR = threads/processes (also fork/flock).

### L0 Kernel (no internal imports)
| module | lines | holds | flags |
|---|---|---|---|
| `__init__.py` | 3 | `__version__` via importlib | ENV? (metadata) |
| `errors.py` | 97 | exception classes | pure |
| `models.py` | 310 | pydantic: `Run`, `RunConfig`, `StoryRun`, `SubtaskRun`, `PhaseRun`, `Attempt`, `Card`, `CardNode`, `HarnessAssignment`, status vocabulary, `max_limit_wait_default` ContextVar | pure (ContextVar only) |
| `paths.py` | 182 | every path under the data dir: `data_dir`, `db_path`, `run_dir`, `attempt_dir`, `project_lock_path`, `boards_dir` | ENV (`XDG_DATA_HOME`, `HOME`), FS (`mkdir`) |
| `runtime/stop.py` | 69 | `StopSignal`, the cooperative stop | pure |
| `runtime/errors.py` | 41 | `EngineError`, importable without pygents | pure |
| `harness/limits.py` | 41 | generic usage-limit hit type | pure (imports `pathlib`) |
| `steps/reducers.py` | 468 | pure gates ported from `task.js` (verification, exploration, review reducers; camelCase/snake_case dual read). No internal imports. | pure |
| `roles/loader.py` | 298 | loads role bundles (TOML policy, system.md, methodology) | FS (reads shipped files) |
| `steps/verify.py` | 516 | runs a card's verification commands in the worktree (`run_suite`) | THR/process (subprocess), SIG (killpg-style), ENV (`AM_RUN_ID`, `AM_CARD_ID`), FS. No internal imports. |

### L1-L4 Core (pure)
| module | lines | imports | flags |
|---|---|---|---|
| `census.py` | 332 | errors, models | pure. Finishes/landed status sets, `find_milestone`, `order_siblings`, `flatten_milestone`, `find_story` |
| `results.py` | 177 | runtime.errors | pure. Result-model name to pydantic model |
| `harness/claude_limits.py` | 94 | harness.limits | pure. Parses the Claude usage-limit line |
| `dag.py` | 418 | census, models | pure. `short_id`, `task_branch`, `base_branch_name`, levels, stacking, `board_levels` |
| `prompt.py` | 570 | dag, models, roles.loader, runtime.errors | FS (writes only to a caller-given path) |
| `workflow/phases.py` | 158 | prompt, roles.loader | pure. `Step`, `AgentPhase`, `Workflow`, `validate()`, `digest()` (hashlib) |

### L5 Adapters (processes, locks)
| module | lines | imports | flags |
|---|---|---|---|
| `locks.py` | 198 | paths | FS, `fcntl` flock, THR (threading), CLK (timeout polling). `ProcessLock`, `project_lock` |
| `detach.py` | 195 | paths | FS, `os.fork`/`os.setsid`, THR/process |
| `argv_guard.py` | 93 | none | ENV (`AM_VERIFY_JSON`), `os.execve` |
| `harness/base.py` | 91 | harness.limits, models | pure Protocol (argv builder) |
| `harness/claude.py` | 99 | harness.claude_limits, limits, models | pure (builds `claude -p` argv) |
| `store/db.py` | 717 | paths | SQL (DDL, 14 tables, `PRAGMA user_version`, `SCHEMA_VERSION = 1`, WAL), FS, CLK (retry backoff) |
| `store/journal.py` | 328 | paths | FS (reads legacy journal files). `JournalLine` envelope, 10 `EventKind`s |

### L6-L7 Store
| module | lines | imports | flags |
|---|---|---|---|
| `store/replay.py` | 332 | models, journal | pure (fold lines to tree, compare) |
| `store/events.py` | 298 | journal | SQL |
| `store/checkpoints.py` | 228 | models, db | SQL |
| `store/leases.py` | 393 | db | SQL (lease, claim, control rows) |
| `store/outbox.py` | 139 | db | SQL (`board_comments`) |
| `store/projects.py` | 45 | db | SQL |
| `store/queries.py` | 502 | models | SQL, CLK? (lease liveness) |
| `store/backup.py` | 103 | paths, db | SQL (online backup), FS |
| `store/writer.py` | 1257 | models, checkpoints, db, events, journal, leases, outbox, projects, queries, replay | SQL, FS, CLK, THR (one writer thread, FIFO queue, `Future`) |
| `store/legacy.py` | 352 | db, events, journal, leases, projects | SQL, FS (reads old per-project dbs via a private copy) |

### L8 Adapters (board, control, launcher)
| module | lines | imports | flags |
|---|---|---|---|
| `board.py` | 396 | locks, models | BRD (the only module that builds a `brd` argv), THR (`WRITE_LOCK` RLock), flock via `locks` |
| `control.py` | 338 | runtime.stop, store.db, leases, writer | SQL, CLK, ENV/`os`+`socket` (pid/host), SIG (`os.kill(pid,0)` liveness), THR (heartbeat, watcher) |
| `harness/launcher.py` | 434 | errors, harness.base, models | HARN (`subprocess.Popen`), SIG, CLK, FS, isolation probes for bwrap/unshare |
| `harness/registry.py` | 27 | harness.base, harness.claude | pure |

### L9-L12 Steps and workflows
| module | lines | imports | flags |
|---|---|---|---|
| `steps/worktree.py` | 398 | locks | GIT (`run_git`, the only place git runs), FS, THR, flock |
| `steps/plan_check.py` | 233 | dag | FS |
| `steps/rollup.py` | 179 | board, census | BRD (`board.set_status`, `show`, `tree`, `write_lock`) |
| `steps/integrate.py` | 319 | steps.worktree | GIT via worktree, FS |
| `steps/docs_commit.py` | 571 | steps.reducers, steps.worktree | GIT via worktree, FS, CLK, hashlib |
| `workflow/task.py` | 120 | dispatch, results, docs_commit, plan_check, reducers, rollup, verify, worktree, phases | pure data (the `TASK` workflow) |
| `workflow/integrate.py` | 32 | results, steps.integrate, reducers, verify, phases, workflow.task | pure data |

### L13-L16 Runtime (only place `pygents` is imported)
| module | lines | imports | flags |
|---|---|---|---|
| `runtime/state.py` | 70 | runtime.stop | pure (ContextVar, `RunDeps`) |
| `runtime/bridge.py` | 91 | harness.launcher | THR (asyncio loop to blocking thread bridge) |
| `runtime/walk.py` | 612 | models, paths, prompt, runtime.errors, store.db, store.writer, phases | SQL via Store, CLK (`_utcnow`), FS |
| `runtime/context.py` | 87 | runtime.walk | pure (JSON pool codec, `module:qualname` tags) |
| `dispatch.py` | 861 | errors, harness.*, models, paths, prompt, results, roles.loader, runtime.bridge/errors/state/walk, store.db/journal/writer, phases | HARN (through launcher), FS, CLK. `AgentRunner`, `DEFAULT_TIMEOUT = 1800.0`, `resolve_target` |
| `runtime/checkpoint.py` | 113 | paths, state, walk, store.checkpoints, phases | SQL, CLK |
| `runtime/compile.py` | 283 | errors, prompt, bridge, context, errors, state, walk, store.db, phases | THR |
| `runtime/engine.py` | 394 | checkpoint, compile, context, state, stop, walk, steps.worktree, store.checkpoints, store.db, phases | CLK, THR, SIG? (asyncio cancellation). `run_subtask`, `run_subtask_async` |

### L17+ Application (orchestration)
| module | lines | imports | flags |
|---|---|---|---|
| `runs.py` | 431 | census, dag, integration (function-local), models, runtime.engine, runtime.walk, steps.worktree, store.checkpoints, store.writer, workflow.task | GIT (`_git_out` through worktree), FS. `CliError` family, `resolve_repo_dir`, `resolve_base_branch`, `mint_run_id`, `RunnerFactory` Protocol, `select_resumable`, `compute_dry_run_plan` |
| `comments.py` | 449 | board, locks, models, runtime.walk, store.outbox, store.writer | BRD (through injected `board_api`), SQL, CLK, flock. Pure `compose_*`, impure `flush` |
| `migrate.py` | 329 | control, paths, store.db/journal/legacy | SQL, FS, hostname (`socket`) |
| `export.py` | 133 | paths, runs, store.db/events/journal/queries | SQL, FS |
| `bases.py` | 392 | dag, models, runs, runtime.engine/stop/walk, steps.integrate/reducers/verify/worktree, store.checkpoints/writer, workflow.integrate | GIT, THR (asyncio), FS. Builds a merged base for a multi-blocker story |
| `integration.py` | 261 | census, dag, models, runs, runtime.engine/walk, steps.integrate/reducers/verify, store.writer, workflow.integrate | GIT via steps, the harness via the resolver phase. `integrate_milestone`, `merge_order` |
| `orchestrate.py` | 3334 | bases, board, census, **cli (module level)**, comments, control, dag, detach, errors, integration, models, paths, runs, runtime.engine/stop, steps.rollup/worktree, store.*, workflow.* | BRD, GIT, SQL, FS, CLK, THR (asyncio plus `to_thread`, grafo). Only `grafo` user. The milestone, story and board runners |
| `cli.py` | 4622 | nearly everything (36 internal modules) | SQL (`sqlite3` imported directly, `cli.py:24`), FS, BRD, CLK, ENV (pops `AM_VERIFY_JSON`), `time`, `socket`, `typer`. Also the `cli.X is runs.X` re-exports (`cli.py:61-85`) |

### Dependency layering summary (what depends on nothing, what sits on top)
- Depends on no internal module: `errors`, `models`, `paths`, `runtime/stop`, `runtime/errors`, `harness/limits`, `steps/reducers`, `steps/verify`, `roles/loader`, `argv_guard`, `__init__`s.
- Then: `census`, `results`, `harness/claude_limits`, `dag`, `prompt`, `workflow/phases`.
- Then adapters: `locks`, `detach`, `harness/base|claude`, `store/db`, `store/journal`, then the rest of `store/*`, then `board`, `control`, `harness/launcher|registry`.
- Then `steps/*`, `workflow/task|integrate`, `runtime/*`, `dispatch`.
- Top: `runs`, `comments`, `migrate`, `export`, `bases`, `integration`, then `orchestrate`, then `cli`. `orchestrate` and `cli` import each other (module-level `orchestrate -> cli`, `cli -> orchestrate`), one cycle at the top.
- The architecture doc counts 30 target layers (L0-L29) after splitting `cli.py`, `orchestrate.py` and adding `clock`, `envelope`, `handoff`, `resolver`, `reset`, `card_run`, `milestone/*`, `board_run`, `resume`, `preview`. None of those new modules exists yet.

Where each I/O kind lives (confinement per architecture §5): SQLite lives in `store/` (but `cli.py:24,3011,3062,3129` also use `sqlite3`). `brd` argv lives only in `board.py`. `subprocess.Popen` for the harness lives in `harness/launcher.py`. `git` runs only through `steps/worktree.run_git`. `fork` and `setsid` live in `detach.py`. `fcntl` lives in `locks.py`. `execve` lives in `argv_guard.py`. The wall clock is read in many places (`_utcnow` copies at `cli.py:201`, `orchestrate.py:322`, `control.py:47`, `dispatch.py`, `runtime/walk.py:221`, plus inline reads in `comments.py`, `store/writer.py`). Environment: `paths.py` (`XDG_DATA_HOME`, `HOME`), `argv_guard.py`, `steps/verify.py`, `cli.py`.

---
## 3. `docs/standards/architecture.md` (about 390 lines) in 15 lines

1. Status: the layering standard for `src/agent_manager/`, measured against master at `3aa57bf`. §6 and §11 describe a target and known exceptions. The target modules are not created yet.
2. Idea (§2): a functional core inside an imperative shell. A workflow is declared data (`workflow/`) interpreted by an engine (`runtime/`, the only home of pygents). The agent-phase runner `dispatch.py` is injected into the engine. The pure core is `census`, `dag`, `prompt`, `results`, `steps/reducers`. Steps are deterministic and make no model calls. One store (`am.db`) is the truth, and the journal is only an export. The edges are thin adapters.
3. §3.1: a 30-layer table (L0 kernel up to L29 `cli.app`), in 6 bands: Kernel (L0), Core (L1-4), Adapters (L5-8), Steps (L9-10), Workflow (L11-12), Runtime (L13-16), Application (L17-25), Interface (L26-29).
4. Band rules: Core never imports an adapter, does no SQLite and spawns no process. Steps may use adapters, never the runtime. Workflow is data and never imports `runtime/` or `dispatch`. Runtime imports `workflow.phases` only. Application never imports `typer` or `cli`. Interface holds only `cli/`, with no business logic.
5. §4.1 Direction: import only from a strictly lower layer. Siblings do not import each other.
6. §4.2: no module-level cycles. §4.3: function-local imports only when the target is lower, with a one-line reason comment. §4.4: `TYPE_CHECKING` imports obey the same rule.
7. §4.5: no re-exports, and `__init__.py` files hold no code. Callers import leaf modules.
8. §4.6: names starting with `_` are never imported across modules. §4.7: see §10.3 before renaming anything a shipped workflow references. §4.8: the table is the source, and a PR that adds or moves a module updates §3.1 and §3.2.
9. §5 confinement: `pygents` only in `runtime/{checkpoint,compile,context,engine}`, `grafo` only in `milestone/schedule`, `typer` only in `cli/`, `sqlite3` only in `store/`, the `brd` argv only in `board.py`, `Popen` only in `harness/launcher.py`, `git` only via `steps/worktree.run_git`, verify commands only in `steps/verify.py`, `fork`/`setsid` only in `detach.py`, `fcntl` only in `locks.py`, data paths only via `paths.py`, `datetime.now` only in a future `clock.py`, `execve` only in `argv_guard.py`. §5.13: `subprocess` is importable only in the §5.5-5.8 modules.
10. §5.14 seams (test substitution): Board (`board` functions, `FakeBoard`), Launcher (`harness.launcher.run_direct`, `FakeLauncher`, injected via `RunnerFactory`), agent-phase runner (`AgentRunner`, `FakeDriver`), Store (the real `Store` under `tmp_path`, no fake store), Clock (a `now` parameter), Git (`worktree.run_git`, real git in `tmp_path`).
11. §6 target decomposition: `cli.py` into use cases plus a `cli/` package; `orchestrate.py` into `milestone/{plan,payloads,lane,schedule,reopen,run}` plus `board_run`; `store.py` into a `store/` package (already done). Moves M1-M13 and cleanup steps S1-S11 are listed in §6.5.
12. §7 where new code goes. §8 comments and docstrings: docstring is contract only, and no narrative references such as `§`, `card [0-9a-f]{8}` or "ported from" in docstrings.
13. §9: the `canceled` spelling migration (landed).
14. §10 frozen contracts: (1) the journal event line (`JournalLine`, `extra="forbid"`, 10 kinds, `gseq` cursoring); (2) the envelope `{"ok":true,"data"}` / `{"ok":false,"error":{"type","message"}}` with exit codes 0/1/3 (`error.type` is the exception class name); (3) workflow identity (the digest names callables as `module.qualname`, and pool models are tagged `module:qualname`, so moving a step, gate or result model breaks resume of checkpointed runs); (4) write order (event and row in one `BEGIN IMMEDIATE` transaction, fenced by the lease token); (5) `steps/reducers` behaviour; (6) the data-dir layout `<data dir>/{am.db(-wal,-shm), backups/, runs/<run-id>/{run.log,report.json,<attempt dirs>}, boards/, projects/<digest>.{board,git}.lock}`.
15. §11 known exceptions form a ratchet list that may only shrink. §12 planned mechanical enforcement is an AST import-graph test (`tests/test_architecture_md.py`, 240 lines, already exists) plus allowlists, and judgment audits (the repo has an `audit` skill).

---
## 4. Run lifecycle (`am run --milestone M`)

1. **CLI** `cli.entry` (`cli.py:697`) calls `argv_guard.reexec_neutral` (replaces the process via `execve` when `--verify` is given, so verify text leaves argv and goes in `AM_VERIFY_JSON`). Typer then dispatches to `cli.run` (`cli.py:2042`). `verify_commands()` reads `--verify` or pops `AM_VERIFY_JSON`. `_check_run_targets()` validates the exclusive options. `parse_harness_timeouts()` checks the 60-86400 bound. `models.max_limit_wait_default.set(...)` sets the ContextVar. `launcher.resolve_isolation()` probes bwrap/unshare. `resolve_base_branch()` resolves the branch.
2. **Dispatch by target** inside `try ... except HANDLED` (`cli.py:1569`): the targets are `dry_run_board/milestone/story`, `orchestrate.detach_*`, `orchestrate.run_board/run_milestone/run_story`, `detach_card`, `run_card`.
3. **`orchestrate.run_milestone`** (`orchestrate.py:2243`) validates `max_concurrent`, then calls `asyncio.run(_run_milestone_async)` (`:2399`) in three stages:
   - Stage 1 `preflight_milestone` (`:1627`): reads the board (`board.roots`, `board.tree`), calls `census.find_milestone` and `flatten_milestone`, plans stories (`dag` levels, `RootPlan` base kind `tip` or `merged`, `story_tips`, `supervisor_plan`), checks `refuse_claimed` (`card:<id>` and `branch:<name>` claims), and checks the git and worktree state. Everything that can refuse runs here, before the store opens.
   - Stage 2 `recorded_milestone_run` (`:1991`): `Store.open`, `cli.run_lease` takes a `control.Lease` with the claims, and the run, with its whole plan, is recorded `pending` (`record_plan` `:808`). On resume, `resumable_milestone_run`, `reopen_rows` and `resume_checkpoints` re-use the recorded run.
   - Stage 3 `run_milestone_engine` (`:2035`): flushes pending board comments (`comments.flush`), then `reroll_stale_stories`, then `control.controlled(supervise(...))`.
4. **Planning and dispatch**: `supervise` (`:1445`) builds a grafo tree with `build_dag_tree` (one node per story, one edge per in-milestone blocker, forwarding `tip_<short id>`). Each story is a `lane` coroutine (`:1125`). `max_concurrent` is enforced by an `asyncio.Semaphore` (`slots`). A story with two or more blockers first builds a merged base through `build_merged_base`, which calls `bases.build` (`bases.py:247`, with its resolver agent on conflicts).
5. **Per subtask**: `StoryRecorder` and `cli.drive_subtask_async` (`cli.py:812`) call `runtime.engine.run_subtask_async` (`runtime/engine.py:118`), which compiles the `TASK` workflow into two generic pygents tools (`runtime/compile.py`) and runs one agent loop per subtask.
6. **Workflow engine and steps** (`workflow/task.py`, in order): `worktree` (step, `worktree.ensure`), `explore` (agent), `mark_in_progress` (step, best effort, `rollup.set_status`), then agent phases `spec`, `validate_spec`, `plan`, `validate_plan` (and a `critic` pair), step `mark_validated` (`plan_check`), step `docs_commit` (gate `stale_branch_gate`), agents `implement`, `review`, step `verify` (`verify.run_suite`, gate `verification_passed_gate`), step `mark_done` (best effort). Exact agent phase names are given by `tests/e2e/conftest.py AGENT_PHASES`: `explore, spec, validate_spec, plan, validate_plan, implement, review` (seven). `runtime/walk.py` evaluates gates (`evaluate_gates`) and runs one step (`run_one_step`). Agent phases go through `dispatch.AgentRunner` (resolves the harness and model, `resolve_target`, renders the prompt, runs the launcher `harness.launcher.run_direct`, validates the result file against `results.py`, retries, waits out usage limits up to `max_limit_wait_hours`). Each phase boundary writes a checkpoint (`runtime/checkpoint.py`, `store/checkpoints.py`) and each lane checks the `StopSignal` between phases.
7. **Outcome precedence** in `run_milestone_engine`: cancel, then any escalated lane, then pause (`stopped`), then done. Each branch calls `store.record_run(...)` with the status, writes the run-end board comment (`comments.compose_run_end` and `post_comment`), and returns the report payload. A story run (`config.story_id` set) records `done` without Integrate.
8. **Integration and final verification**: `integration.integrate_milestone` (`integration.py:184`) merges every story tip in `merge_order` into the `<prefix>/integrate` branch (`integration_branch`), resolves conflicts with the resolver agent (`_resolve_conflict`), then runs `_final_verification` (the `integrate` workflow, `workflow/integrate.py`: an agent phase, then step `verify` with `verification_passed_gate`). It returns `IntegrateSuccess` or `IntegrateEscalation`. The payload gains `integrated`, and the run is recorded `done` or `escalated`.
9. **Output**: back in `cli.run`, warnings are appended (isolation, argv), the envelope is printed with `render`, and exit 1 follows when a run is escalated.

**State storage.** One machine-wide SQLite file `<data dir>/am.db`, where `data_dir = $XDG_DATA_HOME/agent-manager` else `~/.local/share/agent-manager` (`paths.py:15-31`). WAL mode, `SCHEMA_VERSION = 1`. Tables (from `store/db.py` DDL): `projects`, `runs`, `stories`, `subtasks`, `phases`, `attempts`, `checkpoints`, `checkpoint_floors`, `run_controls`, `run_leases`, `run_claims`, `board_comments`, `meta`, `events`. The `events` table is the append-only journal, with a per-run `seq` and a global `gseq`. Every write goes through `store.writer.Store`: one writer thread draining a FIFO queue, each job in `BEGIN IMMEDIATE`, the event and the row it explains committed in one transaction, fenced by the lease token. Reads use a separate connection. There is no JSONL journal on the write path any more: `am export` re-renders `events` as journal-shaped lines (the contract, `JournalLine`), and `am migrate` imports legacy per-project `projects/<digest>.db` and `runs/<id>/journal.jsonl`. On disk beside the db: `runs/<run-id>/{run.log, report.json, attempt dirs (prompt, result, stdout/stderr)}`, `boards/`, `backups/`, `projects/<digest>.{board,git}.lock`. `--detach` forks a child in its own session and writes `run.log` and `report.json`. Worktrees go at `runs.worktree_for` (under the data dir, never in the repository worktree).

**Resume** (`cli.resume_run`, `cli.py:3951`): refusals are read-only and happen before `Store.open` (unknown run, `NotResumableError` for canceled runs, `RunIsLiveError` when the lease is live, and workflow not in `{task, milestone}`). The launcher mode is restored (`--isolation none` forces direct; recorded bwrap/unshare is re-probed). The config copy takes the verify suite (`--verify` replaces it, else the recorded suite), `allow_no_verification` (can only be added), and `--harness-timeout` (replaces both recorded values). A `task` run goes to `_resume_from_checkpoint`. A `milestone` run goes to `orchestrate.run_milestone(None, resume_run_id=run.id)`, which calls `resumable_milestone_run`, `reopen_rows`, and `resume_point` (refuses a changed workflow digest via `_refuse_changed_workflow`) with `resume_checkpoints`, re-using checkpoints keyed by card, with the pool restored through `runtime/context.py`. Board cards already `done` are skipped, and their branches still anchor the next story. `am reset` records a run `canceled` under its own lease when nobody is driving it.

---
## 5. CLI commands (`cli.py`, Typer app `app`; `@app.callback main`)

Output: every command prints one JSON envelope on stdout. Success is `{"ok": true, "data": ...}`. Failure is `{"ok": false, "error": {"type": <exception class name>, "message": ...}}` (`ok_envelope`/`error_envelope`/`render`, `cli.py:195-215`). Rendering is compact with `sort_keys` and `default=str`, and `--pretty` indents (every command takes `--pretty`). `HANDLED` (`cli.py:1569`) is the tuple of exceptions turned into an envelope, including `board.BoardError`, `ValueError`, `CliError` subclasses. Exit codes: 0 ok; `EXIT_ESCALATED = 1` (run or subtask escalated, "a full stop a human has to read"); `EXIT_ERROR = 3` (could not run: any handled error); 2 is Typer's usage errors (`typer.BadParameter`). Streaming commands (`watch`, `logs --follow`) print one JSON object per line instead of one envelope, and errors go to stderr with exit 3.

| command (line) | options | behaviour |
|---|---|---|
| `run` (2042) | `--card ID`, `--milestone ID_OR_TITLE`, `--story ID_OR_TITLE`, `--board` (exactly one target), `--dry-run`, `--detach`, `--max-limit-wait HOURS` (default 0.0, min 0), `--max-concurrent N` (default 4 when unset; only with milestone or board), `--repo-dir` (default `.`), `--base-branch`, `--branch-prefix` (required with card, milestone, story), `--allow-no-verification`, `--verify` (repeatable), `--verify-from-env` (hidden), `--isolation auto\|bwrap\|unshare\|none` (default `auto`), `--harness-timeout [PHASE=]SECONDS` (repeatable, 60..86400), `--pretty` | Drives a card, a story (no Integrate), a milestone (with Integrate) or every open milestone; `--dry-run` shows the plan and writes nothing; `--detach` forks and prints pid and log |
| `status [RUN_ID]` (2505) | `--repo-dir`, `--pretty` | One run as story/subtask/phase/attempt/state table plus the tree (`status_rows`); no id means the latest |
| `runs` (2645) | `--repo-dir`, `--all-projects`, `--limit`, `--before` (run id or ISO timestamp, needs `--limit`), `--pretty` | Run history, newest first |
| `events [RUN_ID]` (2857) | `--escalations`, `--project`, `--after-seq`, `--limit`, `--tail`, `--before-seq`, `--pretty` | Events in `gseq` order with the machine-wide head; `--escalations` lists every run's escalations |
| `logs RUN_ID CARD` (3166) | `--phase`, `--attempt`, `--follow`, `--since-offset`, `--repo-dir`, `--pretty` | One attempt's prompt, result, captured stdout/stderr |
| `watch [RUN_ID]` (3697) | `--all`, `--all-projects`, `--project PATH`, `--since SEQ`, `--follow`, `--since-seq GSEQ`, `--from-now`, `--pretty` | Prints events once, or with `--follow` a hello line then one JSON event per line |
| `resume RUN_ID` (4103) | `--repo-dir`, `--allow-no-verification`, `--verify` (repeatable), `--verify-from-env` (hidden), `--isolation none` only, `--harness-timeout`, `--pretty` | Continues a stopped, escalated or killed run from checkpoints. No `--base-branch`, `--branch-prefix` or `--max-concurrent` (recorded at start) |
| `pause RUN_ID` (4392) | `--repo-dir`, `--pretty` | Records a control request: park at the next phase boundary |
| `cancel RUN_ID` (4404) | `--repo-dir`, `--pretty` | Records a control request: stop at the next phase boundary and close for good |
| `reset RUN_ID` (4540) | `--repo-dir`, `--pretty` | Closes a run nobody drives, recorded canceled under its own lease; refused for `done` runs and live runs |
| `migrate` (4562) | `--pretty` | Merges legacy per-project dbs and journals into `am.db` (once; refused while a run is live) |
| `backup` (4576) | `--out PATH`, `--pretty` | Consistent copy of `am.db` via the SQLite online-backup API (never overwrites) |
| `export RUN_ID` (4595) | `--out PATH`, `--pretty` | A run's `events` rows as journal-shaped JSON lines |

Control-command errors (`cli.py` classes): `NotRunningError`, `DeadRunError`, `NotAcceptingError`, `RunIsLiveError`, `NotResettableError`, `ClaimedError(key, run_id)`, `ParentlessCardError`, `UnknownRunError`, `NotResumableError`, `RepoDirError`, `BaseBranchError`, `CheckpointMismatchError`.

---
## 6. Tests

Totals: 109 `test_*.py` files, 4,030 `def test_` functions, 101,416 lines. Shared non-test helpers: `tests/conftest.py` 822, `tests/e2e/conftest.py` 881, `tests/e2e/fake_claude.py` 971, `tests/storehelpers.py` 78, `tests/legacyhelpers.py` 392, `tests/lockhelpers.py` 102, `tests/eventlines.py` 41, `tests/store/conftest.py` 61, `tests/runtime/conftest.py` 23.

**Tiers** (CLAUDE.md "Test tiers"; enforced in `tests/conftest.py`: `TIER_MARKERS = {git, brd, e2e_fake, soak, e2e}`, `UNIT_BUDGET_S = 0.5`, `GIT_BUDGET_S` 2s, `E2E_CAP = 5`):
| tier | selection | real binaries | budget stated | approx. tests (static) |
|---|---|---|---|---|
| unit | unmarked; default run | none. Stub `brd`/`git`/`claude` first on `PATH` print `forbidden in the unit tier` and exit 99 (`unit_tier_path_shim`). `FakeBoard`, `FakeLauncher`, `FakeDriver` are injected | 0.5 s per test, tier 30 s. A call over budget is turned into a failure | about 3,400 (the remainder) |
| git | `@pytest.mark.git`; default; auto-applied under `tests/steps/` | real `git` in `tmp_path` only | 2 s per test, tier 45 s; the whole default run (unit+git) targets 90 s serial | about 560: `tests/steps/` 392 (note: auto-marked, includes pure `test_reducers` 100 and `test_verify` 87, `test_rollup` 35 which marks itself brd/soak), `test_orchestrate` about 147, `test_cli` about 100, `test_bases` about 31, `test_integration` about 11, `test_fake_claude` about 36 |
| brd | `-m brd`; opt-in | real `brd` binary (adapter contract) | tier 90 s | about 70: `test_board` about 37, `steps/test_rollup` about 18, `test_cli` about 9, `test_tier_guards` about 5 |
| e2e_fake | `-m e2e_fake`; opt-in; auto-applied under `tests/e2e/` except `e2e/test_fake_claude.py` and `e2e/test_run_board.py` (marked one by one) | real git, real brd, the fake `claude` script (`tests/e2e/fake_claude.py`), real child `am` processes | tier 8 min | about 180 in `tests/e2e/` (190 `def test_` there, less the 5 `e2e` tests), plus a few in `test_detach` (3) and `store/test_writer` (1) |
| soak | `-m soak`; opt-in | none special | no budget, "run nightly" | few: `store/test_contention` (6, module-marked), plus single tests in `test_locks`, `test_board`, `test_store`, `harness/test_launcher`, `steps/test_rollup` (2) |
| e2e | `-m e2e`; opt-in | real `claude`, costs real money | none; hard cap 5 tests, each needs a docstring line `justification:` | 5 (`e2e/test_real_harness*.py`: 1+1+1+2) |

Marker counts are from grep of decorator lines, so class-level or parametrized marks are undercounted. Items marked `git` or `brd` are skipped at setup when the binary is missing (`missing_binary`, `pytest_runtest_setup`). Guard tests: `test_tier_guards.py` (755), `test_conftest_tiers.py` (270). No measured runtimes are stated beyond the budgets above (`--durations=15 --durations-min=0.5` prints the slowest). Other meta tests: `test_architecture_md.py` (240, checks the layer table against the AST), `test_audit_suite.py` (425), `test_claude_md.py`, `test_readme.py` (1,459, README pinned), `test_spelling.py` (the `canceled` spelling), `test_package.py`.

**`tests/conftest.py` fixtures and hooks**:
- `isolated_data_home` (autouse): sets `XDG_DATA_HOME` to a tmp dir; `pytest_sessionstart/finish` fail the session if the real `~/.local/share/agent-manager` changed (`_snapshot`).
- `unit_tier_stub_dir` (session) and `unit_tier_path_shim` (autouse): the stub `brd`/`git`/`claude` on `PATH`.
- `stubbed_isolation_probe` (autouse): fakes the bwrap/unshare probe in the unit tier.
- `stubbed_base_branch` (autouse): `cli.resolve_base_branch` returns `requested or "master"` unless the item has `real_base_branch`, `e2e`, `e2e_fake`, `brd` or `soak`.
- `fake_board` and class `FakeBoard` (`conftest.py:534`): an in-memory brd board, installed with `monkeypatch.setattr(board, "run_brd", fake)`. It answers exactly the six argv shapes `board.py` builds (`show`, `tree`, `tree`-roots, `update --status`, `comment add`, `comment list`) with real `CompletedProcess` envelopes, and raises `AssertionError` on any other argv. `add_card`, `add_comment` seed it. `writes` records `("set_status", id, status)` and `("comment_add", id, body, author)`. `tests/test_fake_board.py` (432) pins it against the brd contract. A guard (`BrdFakeBoardGuard`) rejects a `brd`-marked test that also uses `fake_board` unless marked `pins_fake_board`.
- `missing_binary`, `binary_skip_reason`; `E2ETierCap` plugin; the `pytest_collection_modifyitems` default tier marker.
- Git repos: no shared fixture in the top conftest. Tests build repos in `tmp_path` with helper functions (`git(cwd, *args)` at `tests/e2e/conftest.py:107`, `_init_project` `:165`). Step and CLI tests do their own `git init`.
- `tests/e2e/conftest.py`: module-scoped `toolchain`, `project` (a real git repo plus a real `brd` board, with `XDG_DATA_HOME` in tmp), `cards`, `fake_claude_bin` (copies `fake_claude.py` as `claude` on `PATH`), `completed_run`, `run_tree`, `fresh_project`, `milestone_board`, `parallel_board`, `merged_base_board`, `two_story_board`, `two_milestone_board`, `run_milestone_cli`, `rendezvous`, `fake_resolver`, `AmProcesses`/`spawn_am`/`spawn_am_console`/`finish_am` (real child processes), `checkpoint_rows`.
- Fake harness: `tests/e2e/fake_claude.py` (971 lines), a scripted `claude` executable (`FAKE_LOG_NAME = fake-claude.log`) driven by markers (`review_fail_marker`, `pkill_marker`). In the unit tier the harness is faked in-process by `FakeLauncher` and `FakeDriver`, defined in test modules (`test_cli.py`, `test_dispatch.py`, `test_engine.py`); I did not find them in conftest.

**Tests per source module (static `def test_` counts)**: `cli` 648 (`test_cli.py`, 18,463 lines) + 32 (`test_cli_read_only`) + 49 (`test_readme`) + 14/7/5 (`test_cli_migrate/export/backup`); `orchestrate` 376 (11,363 lines); `store/writer` 85 + `test_store.py` 234 (6,574 lines); `store/db` 79; `store/events` 67; `steps/reducers` 100; `steps/verify` 87; `dispatch` 138; `dag` 101; `engine` 91 (`test_engine.py`, 3,051 lines); `models` 87; `prompt` 87; `census` 77; `board` 70 (+33 `fake_board`); `comments` 61; `harness/launcher` 61; `paths` 57; `results` 55; `steps/worktree` 44; `plan_check` 41; `control` 40; `bases` 38; `migrate` 38; `docs_commit` 37; `roles/loader` 37; `runtime/*` 186 together (`resume` 36, `compile` 34, `walk` 30); `integration` 13; `runs` 32; `workflow/*` 71; `locks` 21; `detach` 15; `argv_guard` 20; `e2e/*` 190 (`test_fake_claude` 99).

**Which tiers need what**: real git (git tier, e2e_fake, e2e); real brd (brd tier, e2e_fake, e2e); real harness (only the 5 `e2e` tests); the fake `claude` script (e2e_fake). A port can reuse unit plus git without brd or claude.

---
## 7. Coupling to the board (`brd`)

Single adapter: `board.py` (396 lines). Public functions: `show`, `tree`, `roots`, `set_status`, `comment_add`, `comment_list`, `write_lock`, plus `*_argv` builders, `BoardError`, `BoardComment`, `run_brd` (module-level seam), `WRITE_LOCK`. Statuses `brd update --status` is the only writer.

Call sites outside `board.py` (grep of `board.` and `board_api.`; `board.BoardError` references excluded unless noted):
- `cli.py:1093` `board.show(card_id)`; `cli.py:1099` `board.show(card.parent_id)` (card preflight)
- `cli.py:1427` `board.roots`, `cli.py:1428` `board.tree` (`dry_run_milestone`)
- `cli.py:1459` `board.roots`, `cli.py:1461` `board.tree` (`dry_run_story`)
- `cli.py:1530` `board.roots` (`dry_run_board`)
- `cli.py:3843`, `cli.py:3844` `board.show(subtask)` and `board.show(story)` (`logs`)
- `cli.py:1569` `board.BoardError` in `HANDLED`
- `orchestrate.py:1261`, `:1262` `board.show` through `asyncio.to_thread`
- `orchestrate.py:1683` `board.roots`, `:1688` `board.tree` (`preflight_milestone`)
- `orchestrate.py:1921` `board.roots`, `:1924` `board.tree` (`preflight_story`)
- `orchestrate.py:2961` `board.roots` (`preflight_board`)
- `orchestrate.py:801` `board.BoardError` caught around `rollup.set_status(anchor.id, "done", ...)` at `:800`
- `comments.py:398` `board_api.comment_list`, `:401` `board_api.comment_add`, `:442` `board_api.write_lock(root)` (the `board` module is injected as `board_api`, default `board`, `comments.py:425`)
- `steps/rollup.py:142` `board.write_lock(path)`, `:145` `board.show`, `:149` `board.set_status`, `:155` `board.show(...).parent_id`, `:162` `board.show_argv` (in an error), `:164` `board.tree`, `:171` `board.set_status`, `:160` raises `board.BoardError`
- `workflow/task.py:54`, `:118` declare `rollup.set_status` as steps `mark_in_progress` and `mark_done`, so every subtask run writes status to the board.
- `board.write_lock`: used only at `comments.py:442` and `steps/rollup.py:142` (inside `board.py` at `:325`).
- Tests inject the board by replacing `board.run_brd` (`fake_board` fixture). Code that takes `board_api` (comments) is faked directly.

Other `brd` knowledge:
- `models.Card` (`id, title, status, parent_id, description, blocked_by, created_at`, `extra="ignore"`) and `models.CardNode` (adds `children`, no `parent_id`) in `models.py:270-310`.
- `census.py`: `FINISHED_STATUSES = {done, merged}`, `OUT_OF_PLAY_STATUSES = {canceled, archived}`, `LANDED_STATUSES = {merged} | out of play`. `brd`'s `blocked` status is read as `todo`. `find_milestone` (id, small integer legacy, or title substring; zero or two matches is an error), `order_siblings` (order from `blocked_by` edges between siblings, cycle is an error), `flatten_milestone`, `find_story`. Card shape: milestone (root card) -> story -> subtask (three levels, `parent_id` required: `ParentlessCardError` at `cli.py:112`).
- `dag.py`: `short_id` (first 8 hex characters of the card id, lowercased; a non-id raises), `task_branch` and the derived names (`<prefix>/<slug>-<short id>`, slug optional), `base_branch_name` (`<prefix>/base-<short id>`), `subtask_branch`, story levels by `blocked_by`, `board_levels` (milestones), `DependencyCycleError`, `RootPlan` (`tip` or `merged`). No ref matching against PRs: the docstring at `dag.py:320-330` says a PR's head ref is deliberately not used. I found no PR matching in `dag.py`.
- Comments outbox: table `board_comments` (`store/outbox.py`, `Store` write at `store/writer.py:902`), composed by `comments.compose_*` (pure), flushed by `comments.flush` (`comments.py:~420`) under `board_api.write_lock`, deduped by listing existing comments (`:398`). `orchestrate.post_comment` and `post_comment_async` (`:328`, `:342`) call it, the start-of-run flush is in `run_milestone_engine`, and the author is `"am"`.
- `steps/plan_check.py`, `steps/docs_commit.py`: docstrings say "no brd", they only read and write plan and spec files (card id embedded in file names).
- Locks: `locks.project_lock(root, "board", local=WRITE_LOCK)` gives file `projects/<digest>.board.lock`.
- `AGENTS.md`/README and `roles/bundles/*/system.md` carry the card-shape expectations for agents (not read).

---
## 8. Settings

**`models.RunConfig`** (`models.py:196-244`, the run's recorded knobs, journaled and restored on resume):
| field | type, default, bound |
|---|---|
| `max_concurrent_stories` | `int = 4`, `gt=0` |
| `dry_run` | `bool = False` |
| `launcher` | `Literal["direct","bwrap","unshare","container"] = "direct"` |
| `harness_map` | `dict[str, HarnessAssignment{harness, model}] = {}` (no CLI option sets it; `cli.py:742` says it stays empty and roles use `DEFAULT_HARNESS` and their `policy.toml` model) |
| `story_id` | `str \| None = None` |
| `verify` | `list[str] = []` |
| `allow_no_verification` | `bool = False` |
| `isolation_warning` | `str \| None = None` |
| `harness_timeout` | `HarnessSeconds \| None = None` (`float`, `gt=0`, finite). `None` means 1800 s (`dispatch.DEFAULT_TIMEOUT`) |
| `harness_timeouts` | `dict[str (min_length 1), HarnessSeconds] = {}` (per agent phase) |
| `max_limit_wait_hours` | `float`, `ge=0`, no inf/nan, default from ContextVar `max_limit_wait_default` (0.0) |

`Run` also records `base_branch`, `branch_prefix`, `repo_dir`, `milestone_id`, `workflow`.

**`am run` options**: see the table in section 5. Defaults and bounds: `--max-limit-wait` default 0.0, `min=0`; `--max-concurrent` None, then `DEFAULT_MAX_CONCURRENT = 4` (`cli.py:1342`), must be at least 1 (checked in `run_milestone`); `--repo-dir` `.`; `--isolation` `auto`; `--harness-timeout` 60 (`HARNESS_TIMEOUT_MIN`) to 86400 (`HARNESS_TIMEOUT_MAX`); `--verify` empty list; `--allow-no-verification` False. Run with no `--verify` and no `--allow-no-verification` is refused by the verification gate.
**`am resume` options**: `--repo-dir` `.`, `--allow-no-verification`, `--verify`, `--isolation none` only (default None, restores the recorded launcher), `--harness-timeout` (same 60..86400).
Other tunables in code: `control.CONTROL_POLL_SECONDS = 1.0`, `HEARTBEAT_SECONDS = 5.0`, `LEASE_STALE_SECONDS = 30.0`; `dispatch.DEFAULT_TIMEOUT = 1800.0`; `rollup.MAX_ANCESTRY_DEPTH`.
**Environment**: `XDG_DATA_HOME`/`HOME` (data dir), `AM_VERIFY_JSON` (internal, from argv_guard), `AM_RUN_ID`/`AM_CARD_ID` (injected into verify commands).

**Per-repository versus per-run.** I found no per-repository settings file (no `toml`/config reading apart from `roles/loader`; `grep` for `am.toml`/`.am/` found nothing). "Per repository" in `am` means: `--repo-dir` selects the repository and its brd board; project identity is a `projects` row keyed by the resolved `repo_dir`; claims, board lock and git lock are per repository. Everything else is per run: `base_branch`, `branch_prefix`, verify suite, isolation, timeouts, limit wait, concurrency, all recorded in the run record. `max_concurrent` is not kept on resume of the recorded run beyond `config.max_concurrent_stories` (the orchestrator uses the recorded bound on resume, `run_milestone_engine` docstring). Per role settings (default harness model) live in shipped `roles/bundles/<role>/policy.toml` (roles: coder, explorer, plan_critic, planner, resolver, reviewer, spec_author, spec_critic).

---
## 9. Natural seams (port order, bottom first)

Line counts are approximate (source / tests; tests include helper files). Integer chunk numbers are the suggested order.

1. **Kernel types**: `models`, `errors`, `paths`, `runtime/stop`, `runtime/errors`, `harness/limits`, `__init__`s. Src about 770 / tests about 2,070 (`test_models`, `test_paths`, `test_errors`, `test_package`, `runtime/test_stop`, `harness/test_limits`). Pure except `paths` (ENV, mkdir). Note `paths.py` defines the data-dir layout (frozen contract).
2. **Pure core**: `census`, `dag`, `results`, `steps/reducers`, `prompt`, `roles/loader` (+ 29 data files in `roles/bundles/`), `workflow/phases`, `harness/claude_limits`. Src about 2,500 / tests about 5,800 (`test_census`, `test_dag`, `test_results`, `steps/test_reducers`, `roles/*`, `test_prompt`, `workflow/test_phases`, `workflow/test_declared`, `harness/test_claude_limits`). No I/O except role-file reads. Contracts: reducers camelCase/snake_case dual read, workflow digest.
3. **Locks, detach, argv guard**: `locks`, `detach`, `argv_guard`. Src about 490 / tests about 990 (`test_locks`, `lockhelpers`, `test_detach`, `test_argv_guard`). RISKY: fcntl flock plus thread RLock layering, `os.fork`/`setsid`, `execve`; some tests are e2e_fake or soak.
4. **Store read side and DDL**: `store/db`, `journal`, `events`, `replay`, `queries`, `checkpoints`, `leases`, `outbox`, `projects`, `backup`. Src about 3,090 / tests about 7,040 (`store/test_*` except writer and legacy, `store/conftest`, `storehelpers`). Real SQLite under `tmp_path`, no fake store. `SCHEMA_VERSION = 1`, frozen journal line contract.
5. **Store writer**: `store/writer` (single writer thread, FIFO queue, `BEGIN IMMEDIATE`, lease fence, savepoint batching). Src about 1,260 / tests about 9,200 (`store/test_writer` 2,619, `test_store` 6,574). RISKY: threads, write ordering equals `gseq` order, fencing; `test_contention` and `e2e/test_store_contention` are soak/e2e_fake. This is the heaviest test chunk.
6. **Legacy import and export**: `store/legacy`, `migrate`, `export`. Src about 810 / tests about 2,700 (`store/test_legacy`, `test_migrate`, `test_export`, `legacyhelpers`, `test_cli_migrate`, `test_cli_export`). Optional for a port, since legacy data comes from older `am` only.
7. **Harness adapters**: `harness/base`, `claude`, `registry`, `launcher`. Src about 650 / tests about 1,470 (`harness/test_*`). RISKY: process isolation (bwrap/unshare probes), `Popen`, process-group signals, timeouts; one soak test.
8. **Board adapter, rollup, comments**: `board`, `steps/rollup`, `comments`. Src about 1,020 / tests about 3,855 (`test_board`, `test_fake_board`, `steps/test_rollup`, `test_comments`; `FakeBoard` in `tests/conftest.py`). Needs real `brd` for the brd tier. Board write lock is cross-thread plus cross-process.
9. **Deterministic steps and workflow data**: `steps/worktree`, `verify`, `plan_check`, `docs_commit`, `integrate`, `workflow/task`, `workflow/integrate`. Src about 2,190 / tests about 6,500 (`tests/steps/*` except reducers/rollup, `workflow/test_task`, `workflow/test_integrate`, `test_integrate_workflow`). Real git (git tier). RISKY: `verify.py` runs commands with process-group kill and signals; `worktree` has per-repo locks and thread safety. Frozen: workflow identity (callables named `module.qualname`).
10. **Runtime engine and agent runner**: `runtime/{state,bridge,walk,context,checkpoint,compile,engine}`, `dispatch`, `control`. Src about 2,960 / tests about 12,700 (`runtime/*`, `test_engine` 3,051, `test_dispatch` 3,144, `test_control`). The only `pygents` users. RISKY: asyncio to thread bridge, cancellation, exactly-once checkpointing and resume, the lease heartbeat thread plus control watcher, pid liveness. Note `workflow/task -> dispatch` import to be reversed (move `DEFAULT_TIMEOUT`).
11. **Run drivers (no CLI)**: `runs`, `bases`, `integration`. Src about 1,080 / tests about 2,660 (`test_runs`, `test_bases`, `test_integration`, `test_base_branch`). Real git. Includes the `RunnerFactory` seam and the resolver agent.
12. **Milestone, story and board orchestration**: `orchestrate.py` (to be split per architecture §6.2 into plan, payloads, lane, schedule, reopen, run, board_run). Src about 3,330 / tests about 11,360 (`test_orchestrate`, plus e2e `test_milestone_*`, `test_parallel_milestone`, `test_run_board`, `test_story_run`). The only `grafo` user. RISKY: asyncio, grafo scheduling, semaphore lanes, stop and cancel precedence, detach. Has the `orchestrate <-> cli` cycle; resolving it requires moving the driver, lease, hand-off and envelope helpers out of `cli.py` first (architecture M-steps).
13. **CLI shell**: `cli.py` (to be split per §6.1 into use cases and `cli/{views,output,options,streams,run_command,read_commands,control_commands,app}`). Src about 4,620 / tests about 20,700 (`test_cli`, `test_cli_read_only`, `test_readme`, `test_cli_backup`). Contains the envelope and exit-code contract, `watch`/`logs --follow` streaming, `request_control`, `resume_run`, `status_rows`. Should be ported last; a lot of non-CLI logic (`run_card`, `resume_run`, `drive_subtask`, `run_lease`, `dry_run_*`) is still inside it.
14. **End-to-end and meta tests**: `tests/e2e/*` (about 11,750 lines, 190 tests, fake claude script, real git and brd) and guards (`test_architecture_md`, `test_tier_guards`, `test_conftest_tiers`, `test_audit_suite`, `test_claude_md`, `test_spelling`, `conftest.py`). Port after chunk 13 to confirm production wiring; the 5 `e2e` tests cost real money.

Risk summary: concurrency (chunks 5, 10, 12), process isolation and signals (7, 9, 3), process spawn and fork (3, 12 via `--detach`), resume exactly-once semantics (10, 12).
