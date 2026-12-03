# Card 03.4.1.3 — workflow: the stale base and the repository lock

Card `217474fe`, story S1 of milestone 4. Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (below **M4**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below **P3**), sections 5 to 7. The previous card of the
story, `175188b8` (`docs/superpowers/specs/03-4-1-2-workflow-175188b8.md`, below **C2**), brought `GitPort`, `GitCli`,
`FakeGitPort` and `WorktreeService.ensure` and is the model for shape and maps.

## 1. What this card delivers

The rest of `am`'s `src/agent_manager/steps/worktree.py` at `74cc2a0`: `_ok`, `_checkout_of`, `fast_forward_base`
(l. 202-245), the repository lock (`_REPO_LOCKS`, `_REPO_LOCKS_GUARD`, `_repo_lock`, `git_lock`, l. 248-288), and in
`ensure` the `fast_forward` parameter, the lock around the re-check and the `worktree add`, and the `base_fast_forwarded`
result key (l. 297-398). It delivers:

- the port `RepositoryLock` (hold a repository's git lock around a block), its error `RepositoryLockTimeoutError`
  (domain) and its fake `FakeRepositoryLock`; **no adapter** (§3, the design call);
- the pure rule `checkout_of` in `application/logic/worktree.py`;
- the sequence `StaleBaseService.fast_forward_base` in a new `application/services/stale_base_service.py`;
- `WorktreeService` taking the lock and gaining `fast_forward` and `base_fast_forwarded`;
- the 9 tests of `am`'s `tests/steps/test_stale_base.py` mapped in a new `docs/project/engine-test-map/test_stale_base.md`;
- the 9 `stale_base` cases of `tests/scenario/recordings/seams/steps.json` mapped in a new
  `docs/project/engine-test-map/steps_seam_stale_base.md`;
- the 15 rows of `test_worktree.md` and the 8 rows of `steps_seam_worktree.md` that C2 left to this card, each replaced
  by the test that proves it or kept `left` with a new reason; 2 of those 8 seam cases replayed.

The behaviour is `am`'s. No deviation is decided by this spec (the race noted in §8 item 1 is a Finding left to the
maintainer). An implementer who finds an obvious defect fixes it and writes a section of
`docs/project/engine-deviations.md` (CLAUDE.md, "Rules for every card"), naming the recorded case it differs from.

## 2. Inherited constraints

- Code comes over as it is; a move may reshape layout, never behaviour (card text; P3 §5, P3 §6).
- Pure rules go to `application/logic/` or `domain/`; anything touching git, files, processes or locks goes behind a
  port in `application/ports/`; the sequence is a service (M4 §3 l. 55-66). `uv run xarch where <path>` before every
  new file, source or test (all paths of §3 were checked).
- A port lands with its first user (M4 §3 l. 74-75): `StaleBaseService` and `WorktreeService` name `RepositoryLock`.
- The repository lock is a `ProcessLock` of the `harness` module, reached by `workflow` only through `harness`'s
  `contract/`, by a port of `workflow` with an adapter over `harness`'s controller; adding that use case to `harness`
  is the card "harness: hold a project lock" (M4 §5 l. 96-109, M4 §8 l. 148), card 03.4.3.2.
- Tests in the tier their folder gives, in that tier's shape, no private names, nothing skipped or xfailed, no wall
  clock and no sleeping (M4 §6 l. 120-122, M4 §7 l. 128-131; P3 §7; `docs/project/testing.md`).
- One map per `am` test file; one `steps_seam_stale_base.md`; a case that cannot be driven the same way is listed, not
  forced (M4 §7 l. 133-136).
- The engine speaks as `unlit` (P3 §5): no text a person, agent or repository sees names `am`, `brd`, `AM_` or `am-key:`.
  This card adds one message, the fake's (§4.5); the error's text comes from whoever raises it.
- No `#` comments in `unlit/` or `tests/`; `tests/scenario/` and `/home/mtts/Code/agent-manager-pin` are read, never
  edited, never imported. Never loosen the profile, a guard, a gate or an existing test.
- Test ids of table rows carry no comma: the map meta-test splits a cell on commas.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone.

## 3. Placement and the design call

| What | Path | Part / tier |
|---|---|---|
| `RepositoryLockTimeoutError` | `unlit/modules/workflow/domain/errors.py` (add) | domain; unit test `tests/modules/workflow/domain/test_errors.py` |
| `RepositoryLock` | `unlit/modules/workflow/application/ports/repository_lock.py` (new) | ports; integration test `tests/modules/workflow/application/ports/test_repository_lock.py` |
| `FakeRepositoryLock` | `tests/fakes/fake_repository_lock.py` (new) | fake |
| `checkout_of` | `unlit/modules/workflow/application/logic/worktree.py` (add) | logic; unit test `tests/modules/workflow/application/logic/test_worktree.py` |
| `StaleBaseService` | `unlit/modules/workflow/application/services/stale_base_service.py` (new) | services; integration test `tests/modules/workflow/application/services/test_stale_base_service.py` |
| `WorktreeService` | `unlit/modules/workflow/application/services/worktree_service.py` (edit) | services; `test_worktree_service.py` (edit) |
| argv builders for both services' tests | `tests/modules/workflow/application/services/worktree_answers.py` (edit) | integration support file |
| seam meta-test for `stale_base` | `tests/modules/workflow/application/services/test_stale_base_replay.py` (new) | integration |
| `worktree` lock-case replay | `tests/modules/workflow/application/services/test_worktree_replay.py` (edit) | integration |
| real-git commands of the stale base | `tests/git/modules/workflow/adapters/test_git_cli.py` (edit), `repos.py` (edit) | git tier |

### The design call: the port and its fake here, the adapter in card 03.4.3.2

The card offers two options; this spec takes the smaller consistent one. `harness` has `ProcessLocks` and
`ProcessLock` (`unlit/modules/harness/adapters/process_lock.py`) but no controller use case and no contract command for
holding a lock, so a `workflow` adapter over `harness`'s controller cannot be written without designing that use case
(a lock is held across a block, so it needs a hold-and-release pair or a handle), which is card 03.4.3.2's work. So
this card adds the `workflow` port `RepositoryLock`, its error and its fake, used by both services, and **no adapter**.

`xarch check --strict` accepts this: tried on this card's base with a throwaway port named by `WorktreeService`, the
only finding was `RepositoryLock is a read port with no fake (stand-ins)`, fixed by `FakeRepositoryLock` in
`tests/fakes/fake_repository_lock.py` (the class name must be `Fake` plus the Protocol's name). The dead-code guard does
not force the adapter. Nothing in `harness` changes.

What card 03.4.3.2 then owns, said in the maps as a Finding closed by it: the `harness` use case, the `workflow` adapter
(`xarch where` proposes `unlit/modules/workflow/adapters/harness_locks.py`) that holds `ProcessLocks.lock(Path(repo),
"git")` and maps `harness`'s `LockTimeoutError` to `RepositoryLockTimeoutError(str(error), repo=repo)`, and the bootstrap
wiring of one `ProcessLocks(settings.data_dir)`. The keying of the lock by the repository's real path, the
in-process layer shared by threads and the `flock` shared by processes are `ProcessLocks`' behaviour, already proved in
`tests/modules/harness/adapters/test_process_lock.py`; this card's tests name them as the other half of `am`'s lock
tests (§6).

### Why the stale base is not run on real git end to end

As C2 §3: the `git` tier may import only adapters and domain, and both steps are services, so no tier runs them over
`GitCli`. Each is proved in two halves: the git tier proves what every command `fast_forward_base` issues does to a real
repository (`G`), and the integration tier proves the service issues the right commands in the right order, under the
lock where it must be, for every state (`S`, `SB`). Milestone 5's whole-run replay runs them on real git.

## 4. Observable behaviour

### 4.1 `RepositoryLockTimeoutError` — `domain/errors.py`

`class RepositoryLockTimeoutError(RuntimeError)`, constructed `RepositoryLockTimeoutError(reason: str, *, repo: str)`:
attributes `reason` and `repo` as given; `str(error) == reason`, exactly. Docstring: a repository's git lock was not
obtained within the wait; `repo` names the repository as the caller spelled it, `reason` says why.

### 4.2 `RepositoryLock` — `application/ports/repository_lock.py`

```python
class RepositoryLock(Protocol):
    def held(self, repo: str) -> AbstractContextManager[None]: ...
```

Contract (docstrings): "Where the workflow's steps take a repository's git lock." `held(repo)` returns a context
manager; entering it takes the git lock of the repository at `repo` (an absolute path), waiting at most the lock's
wait, and raises `RepositoryLockTimeoutError` when that wait runs out, holding nothing; leaving it releases the lock,
whatever the block raised, and the block's exception propagates as it is. One lock per repository: every spelling of
one repository (a trailing separator, a `..` hop, a symlink) names the same lock, shared by every thread of the process
and every other `unlit` process; different repositories never block each other. (`contextlib.AbstractContextManager`;
the port imports nothing outside the standard library and its own module.)

### 4.3 `checkout_of` — `application/logic/worktree.py`

`checkout_of(porcelain: str, branch: str) -> str | None`: walking `porcelain.split("\n")`, a line starting with
`worktree ` sets the current path to the rest of the line `.strip()`ped; the first line whose `.strip()` equals
`branch refs/heads/<branch>` returns the current path, which is `None` when no `worktree ` line came before it; no such
line returns `None`. This is `am`'s `_checkout_of` minus its git call; it is not `paths_holding(...)[0]`, which skips a
branch line with no path and keeps looking (C2 §4.4). Contract docstring: the path of the worktree that has `branch`
checked out, or `None`.

### 4.4 `StaleBaseService.fast_forward_base` — `application/services/stale_base_service.py`

`StaleBaseService(git: GitPort, lock: RepositoryLock)`; `fast_forward_base(repo: str, base: str) -> bool`. `repo` is an
absolute path text and `base` a branch name, both already checked by the caller (no checks here). `L` is
`refs/heads/<base>`, `O` is `refs/remotes/origin/<base>`. "`ok(argv)`" means: run it, `True` if it returns, `False` if
it raises `GitError`; any other exception propagates. The sequence, with exact argvs:

1. If not `ok(["-C", repo, "rev-parse", "--verify", "--quiet", L])`: return `False` (`O` is not probed).
2. If not `ok(["-C", repo, "rev-parse", "--verify", "--quiet", O])`: return `False`.
3. `old = git.run(["-C", repo, "rev-parse", L]).strip()`; `new = git.run(["-C", repo, "rev-parse", O]).strip()`
   (a `GitError` here propagates).
4. If `old == new`: return `False` (no `merge-base`). If not `ok(["-C", repo, "merge-base", "--is-ancestor", old,
   new])`: return `False`. Nothing so far takes the lock.
5. `with lock.held(repo):`
   - `checkout = checkout_of(git.run(["-C", repo, "worktree", "list", "--porcelain"]), base)`;
   - `checkout is None`: return `ok(["-C", repo, "update-ref", L, new, old])` (the compare-and-swap: git refuses when
     `L` is no longer `old`);
   - `git.run(["-C", checkout, "status", "--porcelain"]).strip()` non-empty (a modified, staged or untracked file):
     return `False`;
   - else return `ok(["-C", checkout, "merge", "--ff-only", "-q", new])`.

Error paths: a `GitError` from step 3, the `worktree list` or the `status` propagates (inside step 5 the lock is
released first); `RepositoryLockTimeoutError` from `held` propagates and no command of step 5 runs. It never resets,
rewrites, commits, pushes, checks out with `-f` or deletes. The docstring states this contract: fast-forwards local
`base` to `origin/<base>` only when the local branch is a strict ancestor of it, a checked-out base only when its
checkout is clean, and returns whether it moved.

### 4.5 `FakeRepositoryLock` — `tests/fakes/fake_repository_lock.py`

`FakeRepositoryLock(journal: list[list[str]] | None = None, busy: Iterable[str] = ())`, implementing `RepositoryLock`:

- `journal`: the list given (so a test passes `FakeGitPort.calls` and reads lock events interleaved with git argvs),
  else a new list; `busy: set[str]`, the repositories another holder holds, a public set a test may change between
  calls.
- `held(repo)` returns a context manager; on enter, if `repo in busy` it appends nothing and raises
  `RepositoryLockTimeoutError(f"the git lock of {repo} is held by another holder", repo=repo)`; else it appends
  `["lock", repo]`; on exit, whatever the block raised, it appends `["unlock", repo]` and lets the exception propagate.
- Keys are the text as given: the fake does not resolve spellings (said in its docstring; that half is `ProcessLocks'`,
  §3).

### 4.6 `WorktreeService` — edit

`WorktreeService(git: GitPort, files: Files, lock: RepositoryLock)`, building its own `StaleBaseService(git, lock)`;
`ensure(branch, base, worktree, repo_dir, fast_forward: bool = False) -> dict[str, object]`. C2 §4.5 holds, with these
changes (`R` the repo text):

1. After `worktree_existed` is computed (step 3 of C2) and before the origin probe:
   `base_fast_forwarded = bool(fast_forward) and stale_base.fast_forward_base(R, base)`. With `fast_forward` false no
   stale-base command runs. It runs whether or not the worktree exists (as `am`).
2. When the worktree does not exist, the re-check `worktree list` and the `worktree add` (or the finding that it now
   exists) run inside `with lock.held(R):`; the reads before and the `rev-list` after stay outside. An existing
   worktree takes no lock in `ensure`.
3. The result is C2's six keys in order, then `"base_fast_forwarded": True` as a seventh key only when the base moved;
   never the key with `False`.
4. `RepositoryLockTimeoutError` from either lock propagates: from the stale base's, before the origin probe; from the
   add's, before the re-check, with no add and no `rev-list`. A `GitError` from the re-check or the add propagates
   after the lock is released.

The docstring gains: the `fast_forward` contract and the seventh key; that the re-check and the add hold the
repository's git lock; that a lock timeout propagates.

## 5. Tests

Whole messages and whole call lists are asserted. Test ids below are the ones the maps cite.

### 5.1 Unit — `tests/modules/workflow/domain/test_errors.py` (add)

`test_a_repository_lock_timeout_carries_its_repository`: `reason` and `repo` as given, `str()` is the reason, a
`RuntimeError`.

### 5.2 Unit — `tests/modules/workflow/application/logic/test_worktree.py` (add)

`test_the_checkout_of_a_branch` (table): checked out in the main worktree → its path; in a linked worktree → that
path; checked out nowhere → `None`; only a branch sharing a prefix (`main2`) → `None`; a padded branch line matches; a
detached record before the match is skipped; a branch line before any `worktree` line → `None` even when a later record
holds it; `""` → `None`.

### 5.3 Integration — `tests/modules/workflow/application/ports/test_repository_lock.py` (new)

Pins `FakeRepositoryLock` to the port: `test_holding_journals_the_lock_and_its_release` (`["lock", r]`, then the block,
then `["unlock", r]`, into a journal given or its own); `test_a_block_that_raises_releases_the_lock_and_the_error_propagates`;
`test_a_busy_repository_times_out_holding_nothing` (exact message, `repo` attribute, nothing journaled, the block not
run); `test_another_repository_is_not_busy`; `test_busy_may_change_between_holds`.

### 5.4 Integration — `tests/modules/workflow/application/services/test_stale_base_service.py` (new, `SB`)

One Given/When/Then table, `test_fast_forward_base` (given: scripted git answers and `busy`; when: `("/abs/repo",
"main")`; then: the returned bool or the raised error **and** the whole `FakeGitPort.calls`, lock events included). Rows:

1. a checked-out clean base behind origin is merged `--ff-only`: `True`; calls: verify `L`, verify `O`, rev-parse `L`,
   rev-parse `O`, merge-base, `lock`, worktree list, `status` in the checkout, `merge --ff-only -q <new>` in the
   checkout, `unlock` (am l. 57);
2. a base checked out nowhere is moved by `update-ref L new old`: `True` (am l. 72);
3. a base checked out in a linked worktree (a path with a space): `status` and `merge` run `-C` that path;
4. local-only commits (merge-base fails): `False`, no lock taken (am l. 83);
5. a dirty checkout (` M a\n`): `False`, no merge, the lock released (am l. 94);
6. only an untracked file (`?? x\n`): `False`, as dirty;
7. a status of `"\n"` alone is clean: merged;
8. the local branch is missing: `False`, one call;
9. origin's branch is missing: `False`, two calls;
10. local and origin at one commit: `False`, no merge-base, no lock;
11. a refused compare-and-swap (`update-ref` raises): `False`, the lock released;
12. a refused `merge --ff-only`: `False`, the lock released;
13. `rev-parse L` fails after its verify succeeded: the `GitError` propagates as that object;
14. `worktree list` fails under the lock: it propagates, `["unlock", repo]` is the last entry;
15. the repository's lock is busy: `RepositoryLockTimeoutError` propagates; calls end at merge-base;
16. an error other than a git failure from a probe (an unscripted argv's `LookupError`) propagates, not read as
    `False`.

Plus `test_the_stale_base_never_rewrites`: over every row's calls, no argv contains `reset`, `rebase`, `commit`,
`push`, `clean`, `-f`, `--force` or `branch` followed by `-D`/`-f`.

### 5.5 Integration — `tests/modules/workflow/application/services/test_worktree_service.py` (edit, `S`)

Every row builds `FakeRepositoryLock(journal=git.calls, busy=...)` and passes it as the third argument. The expected
call lists of every existing row that re-checks gain `["lock", REPO]` before the re-check and `["unlock", REPO]` right
after the add (or the re-check that finds the worktree); `FRESH` and the rows using it change accordingly. Row ids are
kept. The rows "a folder that is not a registered worktree surfaces gits failure", "a branch live at another path
surfaces gits failure" and "a stale path now holding a file surfaces gits failure from add -f" now also prove the lock is
released after git's error. New rows:

22. `a stale base is fast-forwarded and reported`: `fast_forward=True`, base behind origin and checked out clean; the
    stale-base calls (with their own lock and unlock) sit between the first worktree list and the origin probe; the
    result is the six keys then `base_fast_forwarded: True`, seven keys in that order (am l. 57);
23. `a base that does not move is not reported`: `fast_forward=True`, merge-base fails; six keys (am l. 83, 94);
24. `without fast forward no stale base command runs`: `fast_forward` omitted on the same answers as row 22; the calls
    are exactly the fresh ones, six keys (am l. 107);
25. `an existing worktree still fast-forwards its base`: live worktree, `fast_forward=True`, stale base: the stale-base
    lock is taken, the worktree lock is not, `base_fast_forwarded` True;
26. `a busy lock stops the add`: `busy={REPO}`, fresh worktree: `RepositoryLockTimeoutError` propagates, calls are
    `[REFS, LIST, PROBE]`, no re-check, no add, no rev-list (am l. 915);
27. `an existing worktree takes no lock`: `busy={REPO}`, live worktree: the existing result, no lock entry (am l. 813);
28. `another repository's lock never blocks this one`: `busy={"/abs/other-repo"}`, fresh worktree: created (am l. 794);
29. `a busy lock stops the stale base`: `busy={REPO}`, `fast_forward=True`, base behind: the error propagates before the
    origin probe.

Row 21 (exactly six keys) stays for every row without the seventh key; `test_no_forbidden_git_operation_runs_on_any_path`
covers the new rows (its list gains `update-ref` only if it is ever run with `-d`: assert no `-d`).

### 5.6 Git tier — `tests/git/modules/workflow/adapters/` (edit)

`repos.py` gains `behind_origin(root: Path) -> tuple[Path, Path]` (`am`'s `clone` fixture through `GitCli`: a bare
`origin.git`, a `seed` repository on `main` with commit `a` pushed, `local` cloned from origin with a repository-local
identity and `commit.gpgsign false`, then `upstream-only` committed in seed, pushed and fetched into local; returns
`(local, seed)`) and `upstream(local)`-style helpers only if the table needs them.

`test_git_cli.py` gains `test_what_each_stale_base_command_does_to_a_repository` (table: arrange, argv, what is asserted
after; ids without commas):

- `rev-parse --verify --quiet refs/heads/main` and `refs/remotes/origin/main` in `local` print one sha line;
  `refs/remotes/origin/nope` fails with exit 1 and `no output`;
- `merge-base --is-ancestor <main> <origin/main>` exits 0 with no output in `local`; reversed it fails with exit 1;
  after a local-only commit on `main` it fails with exit 1;
- `worktree list --porcelain` in `local` holds `branch refs/heads/main` under `local`'s own path, and after `switch -c
  other` no record holds `main`;
- `update-ref refs/heads/main <new> <old>` with `main` not checked out moves `main` to `new`; with a wrong `old` it
  fails non-zero and `main` stays;
- `status --porcelain` in a clean `local` prints nothing, after editing `a` prints ` M a`, with an untracked file
  prints `?? <name>`;
- `merge --ff-only -q <new>` in a clean `local` moves `main` and its files to `new` (`upstream-only` present) and
  prints nothing (am l. 57);
- after `update-ref` moves a non-checked-out `main`, `worktree add <wt> -b task-1 origin/main` gives a worktree whose
  `rev-list --count main..HEAD` is `0` (am l. 57's last assertion).

### 5.7 Seam replay and meta-tests

**`test_stale_base_replay.py` (new, `SR`):** `test_every_recorded_stale_base_case_is_mapped`: the recording holds 9
`stale_base` cases with unique ids; the 5 that call `ensure` and the 4 that call `commit_documents` (by their last
`call` step) are exactly the two id sets held as literals; of the 5, exactly
`a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches` and
`a_base_that_is_not_checked_out_is_moved_by_update_ref` recorded `base_fast_forwarded`. No case is replayed (§6.2).

**`test_worktree_replay.py` (edit, `R`):** a new set `REPLAYED_HOLDING` of the 2 cases
`worktree.a_different_repository_is_never_blocked_by_this_ones_lock` and `worktree.an_existing_worktree_takes_no_lock`,
removed from `LEFT`; `test_every_recorded_worktree_case_is_mapped` asserts `(16, 2, 3, 27)` and the union of the four
sets is the 48 ids; its `calls` check stays over `REPLAYED` only. New `test_a_lock_case_answers_what_am_recorded`,
parametrized over those 2 cases: `<case>` expanded to `/case` (`expand`); `FakeGitPort` scripted as a fresh repository
answers (refs `main`; the worktree list of the repository alone, then, after the add, with the new worktree; no
origin; the add `""`; rev-list `"0\n"`); `FakeFiles` with the worktree's folder; each `ensure` step run in order, a
`holding` step putting its `path` in `FakeRepositoryLock.busy` for its inner steps and taking it out after; `repo`
steps need nothing. Asserted: the answers equal the expanded recorded `returned`, and every inner call of a `holding`
step returned (the recorded `finished: [true]`).

## 6. The maps

Format as `docs/project/engine-test-map/README.md`. Abbreviations as C2 §6, plus `SB`
`tests/modules/workflow/application/services/test_stale_base_service.py`, `PL`
`tests/modules/workflow/application/ports/test_repository_lock.py`, `SR`
`tests/modules/workflow/application/services/test_stale_base_replay.py`, `HL`
`tests/modules/harness/adapters/test_process_lock.py`. Every `left` row that names tests counts as `Left`.

### 6.1 `test_stale_base.md` (new; 9 rows)

`Source:` `am` at `74cc2a0`, `tests/steps/test_stale_base.py`, testing `src/agent_manager/steps/worktree.py`
(`fast_forward_base`) and `docs_commit.py`. Card `217474fe`. `## Where each name went`: `_ok` → the services' handling of
`GitError` as `False`; `_checkout_of` → `checkout_of` (logic) plus the service's `worktree list`; `fast_forward_base` →
`StaleBaseService.fast_forward_base`; `_REPO_LOCKS`, `_REPO_LOCKS_GUARD`, `_repo_lock`, `git_lock` → the port
`RepositoryLock`, whose adapter over `ProcessLocks.lock(root, "git")` is card 03.4.3.2's; `_git`, `_init`, `_commit`,
`clone` → `git`, `init_repo`, `commit`, `behind_origin` in `repos.py`; `_documents`, `_commit_documents`, `repo` → card
03.4.1.5.

Rows:

- l. 57, 72, 83, 94, 107: `reshaped`, each naming its `SB` row(s), its `S` row (22-24) and its `G` rows; note "proved
  in two halves (Finding 1)".
- l. 139, 155, 170, 184: `left`, "`docs_commit` stale-branch retirement: card 03.4.1.5" (M4 §8 l. 146, the fifth card
  of S1).

`## Findings`:

1. The stale base is proved in two halves, never on real git end to end (§3). Milestone 5.
2. The repository lock is the port `RepositoryLock` with a fake; the adapter over `harness`, the `harness` use case
   and the bootstrap wiring are not in this card. Closed by card 03.4.3.2.
3. A checked-out base is re-checked for cleanliness under the lock but not for its tip: if another writer moved it
   between the ancestor check and the lock, `merge --ff-only` either refuses (`False`) or finds nothing to do and the
   step reports `True` without having moved it. No commit can be lost. The maintainer's call.

### 6.2 `steps_seam_stale_base.md` (new; 9 rows)

`Source:` card `217474fe`; the 9 cases whose `call` is `stale_base`. Rows: the 5 `ensure` cases `left`, each naming the
`SB`, `S` and `G` tests of its `am` test, reason Finding 1 (the recording holds the final repositories, not the git calls,
so the step cannot be replayed over `FakeGitPort`); the 4 `commit_documents` cases `left`, "card 03.4.1.5". Pinned by
`SR::test_every_recorded_stale_base_case_is_mapped`. `## Findings`: 1. the real-git cases: Milestone 5.

### 6.3 `test_worktree.md` (edit)

- Finding 3 becomes: the lock is the port `RepositoryLock` with a fake, `fast_forward` and `base_fast_forwarded` are
  here; what remains is the adapter. Closed by card 03.4.3.2. Add Finding 5: threads on real git (l. 631, 685, 1076) are
  proved in halves: `S` shows the re-check and the add held under the lock and the re-check finding the other thread's
  worktree, `HL` shows two threads serialise on one lock. Milestone 5.
- `Where each name went`: the row for `_ok` … `git_lock` points at `test_stale_base.md`'s table.
- l. 747, 771, 1127: `reshaped`, same tests, note "the lock released after git's error: the journal of `S`".
- l. 794, 813, 915: `reshaped`, `S` rows 28, 27, 26.
- l. 589 (`HL::test_one_object_per_real_path`), 602 (`HL::test_the_file_differs_per_name_and_per_root`), 611
  (`HL::test_two_registries_share_one_object_per_file`), 834 (`HL::test_nesting_on_one_thread_takes_one_flock`), 846
  (`HL::test_one_object_per_real_path`), 857 (`HL::test_a_lock_held_by_another_process_times_out_then_is_acquired`):
  `left`, naming the `HL` test, "the lock's keying, layers and waiting are `ProcessLocks`'; the git lock's adapter:
  card 03.4.3.2".
- l. 631, 685, 1076: `left`, naming `S::test_ensure[a worktree another process created before the re-check is not added]`,
  the `S` fresh row and `HL::test_two_threads_serialise_on_the_in_process_layer`, "Finding 5".
- `## Added`: the new `U`, `E`, `PL` tests and `S` rows 25 and 29.

### 6.4 `steps_seam_worktree.md` (edit)

Finding 2 becomes: 2 lock cases replayed over `FakeRepositoryLock`; the 6 others build real repositories or run real
threads and observe the real lock (`locks_free`, `overlap_peak`), each naming its `S` rows and `HL` test; Milestone 5.
Rows: the 2 `replayed` with `R::test_a_lock_case_answers_what_am_recorded[<id>]`; the 6 `left` with their tests named.
The intro's counts become 16 + 2 replayed by `R`, 3 by `GR`, 27 left.

### 6.5 Not edited

`README.md` (its milestone 4 section is story S7's), `test_locks.md`, `docs/project/engine-deviations.md` (no deviation
decided), anything in `harness`.

## 7. Out of scope

- The `workflow` adapter of `RepositoryLock`, the `harness` hold-a-lock use case and contract command, bootstrap wiring:
  card 03.4.3.2.
- `docs_commit`'s stale-branch retirement and its 4 tests and 4 cases: card 03.4.1.5. `refresh_git`, the other user of
  `am`'s `git_lock`: milestone 5.
- Any controller use case, contract command or `cli/` wiring of the step (M4 §3 l. 76-78).
- Editing `tests/scenario/`, the pinned `am` checkout, the profile or a guard.

## 8. Review focus for the planner

Inputs the `am` tests do not exercise that are most likely to bite; each has its row above:

1. Another writer moves the local base between the ancestor check and the lock: the compare-and-swap refuses (`SB` row
   11, `G` wrong-`old` row); a checked-out base may report a move that was not this step's (Finding 3).
2. Untracked files make a checked-out base dirty and stop the fast-forward (`SB` row 6, `G` status row).
3. The lock times out in the stale base rather than the add: the error propagates out of `ensure` before the origin
   probe (`S` row 29).
4. The base checked out in a linked worktree, at a path with a space: `status` and `merge` run there, not in the
   repository (`SB` row 3).
5. A failing `worktree list` or `status` under the lock: the error propagates and the lock is released (`SB` row 14).

## 9. Done when

- Every file of §3 exists where `xarch where` put it; the tests of §5 pass; the maps of §6 are written with every row.
- `xarch check --strict` reports no finding (in particular no port without a fake).
- `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` are green.
