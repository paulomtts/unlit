# Card 03.4.1.5 — workflow: docs_commit, backfilling the trailer and retiring a stale branch

Card `9f7e3355`, story S1 of milestone 4. Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (below **M4**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below **P3**), sections 5 to 7. The previous card,
`3429c885` (`docs/superpowers/specs/03-4-1-4-workflow-docs-3429c885.md`, below **C4**), brought the rest of the step
(`DocsCommitService`, the logic file, the git-tier table, both maps); it is the model and this card extends its files.

## 1. What this card delivers

The middle of `am`'s `src/agent_manager/steps/docs_commit.py` at `74cc2a0`: `_is_stamped`, `_split_commit`,
`_SIGNATURE_HEADERS`, `_rebuild_commit`, `_resolves`, `_preserved`, `_git_ok` (l. 235-311), `_retire_stale_branch`
(l. 314-383), `_backfill` (l. 386-465), and the two calls `commit_documents` makes to them (l. 518-521) with the
`preserved_ref` key they add to its result. Before the documents are committed, every commit of the unmerged task branch
that carries no well-formed `Plan-Hash` trailer is rewritten to carry the current one, and a branch whose own commits all
belong to an older plan is preserved under a ref and recreated at its base. It delivers:

- the pure rules, added to `application/logic/docs_commit.py`;
- a new port `Scratch` (a file outside every repository, handed to `git hash-object`), its adapter `TempScratch` and its
  fake `FakeScratch`;
- a new service `DocsBackfillService` (the two git sequences), used by `DocsCommitService`, which now takes a `Scratch`
  and the kernel `Clock` and fills `backfilled` and `preserved_ref`;
- what each new git command does to a real repository, in the git tier;
- the rows this card owns in four maps: `test_docs_commit.md` (16 rows), `test_stale_base.md` (4 rows),
  `steps_seam_docs_commit.md` (17 rows, plus 2 of card `3429c885` whose recorded calls hold this card's probes),
  `steps_seam_stale_base.md` (4 rows);
- one section of `docs/project/engine-deviations.md`: the stale ref and the scratch folder are named for `unlit`
  (§4.6).

## 2. Inherited constraints

- Code comes over as it is; a move may reshape layout, never behaviour, except an obvious defect, which is fixed and
  written up (card text; P3 §5 l. 112-116, P3 §6 l. 161-162; M4 §6 l. 123-125).
- Pure rules go to `application/logic/` or `domain/`; git, files, the clock behind a port or the kernel `Clock`; the
  sequence is a service (M4 §3 l. 55-66). `uv run xarch where` before every new file; every path of §3 was checked.
- A port lands with its first user (M4 §3 l. 74-75): `Scratch`'s user is `DocsBackfillService`, in this card. The clock
  is the kernel's `Clock` (`unlit/kernel/time.py`); a clock port is forbidden in `application/ports/` (its
  `xarch where` litmus: "a generic primitive with no business meaning (such as `Clock`) belongs in `kernel/`").
  `GitPort` and `Files` are reused unchanged.
- Git only through `GitPort` (M4 §3 l. 60-62). Services never call `Path.resolve`, `os.environ` or the clock directly.
- The engine speaks as `unlit` (P3 §5 l. 112-116; card text): `am`'s `refs/am/stale/` becomes `refs/unlit/stale/`, its
  scratch prefix `agent-manager-docs-commit-` becomes `unlit-docs-commit-`. The reflog message
  `docs_commit: backfill Plan-Hash <hash>`, the subject and the trailer have no `am` word and stay.
- Tests in their folder's tier and that tier's shape; no private names; nothing skipped or xfailed; no wall clock:
  the clock is a `FakeClock` and its `reads` are counted (M4 §6 l. 120-122, M4 §7 l. 128-131;
  `docs/project/testing.md`). The git tier imports only adapters and domain (C4 §3 "Why the step is proved in two
  halves"), so it writes the rebuilt commit texts literally, never through the logic.
- One map row per `am` test; a seam case not driven the same way is listed, not forced; a case where `unlit` differs
  because of a decided deviation is in the deviations file with its case id (M4 §7 l. 133-136; card text).
- No `#` comments; docstrings state the contract only (no `am`, no history). `tests/scenario/` and the `am` pin are read,
  never edited. Never loosen the profile, a guard, a gate or an existing test: existing expected call lists grow by
  the probes this card adds (that is the behaviour change), and no assertion is dropped.
- Test ids carry no comma (the map meta-test splits cells on commas).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, green on this card alone.

## 3. Placement

| What | Path | Part / tier |
|---|---|---|
| `is_stamped`, `split_commit`, `rebuild_commit`, `linear_range`, `excluded_range`, `stale_ref`, `STALE_REF_PREFIX`, `BACKFILL_REFLOG` | `unlit/modules/workflow/application/logic/docs_commit.py` (add) | logic; unit `tests/modules/workflow/application/logic/test_docs_commit.py` (`U`, add) |
| `Scratch` | `unlit/modules/workflow/application/ports/scratch.py` (new) | ports; integration `tests/modules/workflow/application/ports/test_scratch.py` (`SC`, new) |
| `FakeScratch` | `tests/fakes/fake_scratch.py` (new) | fake |
| `TempScratch` | `unlit/modules/workflow/adapters/temp_scratch.py` (new) | adapter; unit `tests/modules/workflow/adapters/test_temp_scratch.py` (`TS`, new; real files in `tmp_path`, as `test_disk_files.py` does) |
| `DocsBackfillService` | `unlit/modules/workflow/application/services/docs_backfill_service.py` (new) | services; integration `tests/modules/workflow/application/services/test_docs_backfill_service.py` (`B`, new) |
| `DocsCommitService` gains the two calls | `unlit/modules/workflow/application/services/docs_commit_service.py` (edit) | services; `S` (`test_docs_commit_service.py`, edit) |
| shared argv builders and commit texts of `B`, `S`, `R` | `tests/modules/workflow/application/services/docs_commit_answers.py` (edit) | integration support file |
| seam replay | `tests/modules/workflow/application/services/test_docs_commit_replay.py` (`R`, edit), `test_stale_base_replay.py` (`SR`, untouched: its 4 retirement cases stay `left`) | integration |
| real-git commands | `tests/git/modules/workflow/adapters/test_git_cli.py` (`G`, edit), `repos.py` (edit) | git tier |

Why a second service: the two sequences are about 120 lines with tables of their own; `DocsCommitService` builds one
`DocsBackfillService(git, scratch, clock)` in its constructor and calls it, so the wiring stays one object. Why a port
for the scratch file: `GitPort.run` has no stdin, so `hash-object -w` reads a file, and that file must be outside the
worktree (a stray file there fails `review`'s porcelain check). Changing `GitPort` (frozen by card `175188b8`) is
avoided.

Why still two halves: `DocsBackfillService` and `DocsCommitService` are services; no tier runs them on real git
(C4 §3). `B` and `S` prove the commands, their order and the answers read; `G` proves what each command does to a real
repository. Milestone 5's whole-run replay runs them together.

## 4. Observable behaviour

`W` is the worktree text, `base` the stripped base branch, `D` the plan hash, `S`/`P` the documents' relative texts.
Every git call is `git.run(["-C", W, ...])`. "Resolves `X`" means `["-C", W, "rev-parse", "--verify", "--quiet",
f"{X}^{{commit}}"]` returns (any `GitError` is "does not resolve").

### 4.1 Pure rules — `application/logic/docs_commit.py` (add)

- `is_stamped(message: str) -> bool`: some line of `message.split("\n")` starts with `TRAILER_PREFIX` and the rest,
  right-stripped, is accepted by `gates.is_plan_hash`. Any well-formed hash counts, another plan's included;
  `Plan-Hash: zzz`, an upper-case hash, a 9-character hash, an indented line and `Plan-Hash:0123abcd` do not.
- `split_commit(raw: str) -> tuple[list[str], str]`: `raw` partitioned at its first `"\n\n"`: the header part split on
  `"\n"`, and the message after it, untouched (blank lines inside it kept). No `"\n\n"`: the headers are all of `raw`,
  the message `""`.
- `rebuild_commit(headers: list[str], parent: str, message: str) -> str`: `"\n".join(kept) + "\n\n" + message`, where
  `kept` is `headers` in order with each `parent <x>` line replaced by `parent <parent>`, and every `gpgsig` or
  `gpgsig-sha256` header dropped together with its continuation lines (lines starting with a space). A continuation
  line of any other header is kept. Every other header (`tree`, `author`, `committer`, `encoding`, ...) is kept byte
  for byte, so names, emails, dates and time zones survive. No `parent` line is added when there is none.
- `linear_range(listing: str) -> list[tuple[str, str]] | None`: the `(commit, parent)` pairs of a `git rev-list
  --parents` listing, in its order, blank lines skipped; `None` when any row has other than two tokens (a merge, or a
  root). An empty listing is `[]`.
- `excluded_range(base: str, origin_resolves: bool) -> list[str]`: `[f"^{base}"]`, plus `f"^origin/{base}"` when
  `origin_resolves`.
- `STALE_REF_PREFIX = "refs/unlit/stale/"`; `stale_ref(head_ref: str, tip: str, now: datetime) -> str`:
  `f"{STALE_REF_PREFIX}{head_ref.removeprefix('refs/heads/')}/{tip[:8]}-{now.strftime('%Y%m%dT%H%M%SZ')}"`. `now` is the
  kernel clock's reading, UTC by its contract; it is formatted as given.
- `BACKFILL_REFLOG = "docs_commit: backfill Plan-Hash {digest}"`: the reflog message of the backfill's branch move.
- `branch_carries` (existing) is reused for "this message carries `D`": whole-line equality on stripped lines.

Each constant has a docstring stating its contract, in the file's existing style.

### 4.2 The port `Scratch`, its fake and its adapter

`Scratch(Protocol)`, docstring "Where the workflow writes a file it hands to a program and then forgets":

- `holding(content: bytes) -> AbstractContextManager[Path]`: a context manager whose value is the absolute path of a
  file holding exactly `content`, alone in a new folder outside every repository. Leaving it removes the file and its
  folder whatever the block raised; the block's exception propagates.

`FakeScratch(path: Path = Path("/scratch/unlit-docs-commit-fake/commit"), journal: list[list[str]] | None = None)`:
`holding(content)` appends `content` to `written`, appends `["hold", str(path)]` to `journal`, yields `path`, and on
leaving appends `["release", str(path)]` whatever the block raised. `journal` is the list given, kept as that object
(pass `FakeGitPort.calls` to read holds interleaved with git argvs, as `FakeRepositoryLock` does), else a new list.
Nothing touches the disk.

`TempScratch(parent: Path | None = None)`: `holding` makes a folder with `tempfile` under `parent` (else the system's
temporary folder), its name starting `unlit-docs-commit-`, writes `content` to `commit` in it, yields that path, and
removes the folder on leaving, an exception included. Two holdings never share a folder.

### 4.3 `DocsBackfillService(git: GitPort, scratch: Scratch, clock: Clock)`

#### `retire_stale_branch(worktree: str, base_branch: str, digest: str, documents: tuple[str, str]) -> str | None`

Contract: preserves and recreates a branch whose own commits all belong to an older plan; returns the preserved ref, or
`None` when nothing was done. No commit is rewritten. Sequence:

1. Resolves `base`, else `None` (one call).
2. `symbolic-ref -q HEAD`: a `GitError` (detached `HEAD`) is `None`; `ref = out.strip()`; not starting `refs/heads/`
   is `None`.
3. Resolves `origin/<base>` → `excluded = excluded_range(base, ...)`.
4. `rev-list --parents HEAD <excluded...> --` → `linear_range`; `None` (a merge or a root) or `[]` is `None`.
5. For each commit, in the listing's order (newest first): `cat-file commit <sha>`; its message (`split_commit`) not
   `is_stamped`, or carrying `D` (`branch_carries(message, D)`), is `None` at once, with no further `cat-file`.
6. `status --porcelain -- . :(exclude)<S> :(exclude)<P>`: anything but whitespace is `None` (work a person or a killed
   run left).
7. `rev-parse --verify HEAD^{commit}` → `tip` (stripped).
8. `stale = stale_ref(ref, tip, clock.now())`: the clock is read exactly once, here and nowhere else.
9. `update-ref <stale> <tip>`.
10. Resolves `origin/<base>` again; if it does and `merge-base --is-ancestor <base> origin/<base>` succeeds, the new
    base is `origin/<base>`, else `<base>` (a `GitError` of `merge-base` is "no").
11. `reset --hard -q <new base>`; returns `stale`.

A `GitError` of steps 4, 5, 6, 7, 9 or 11 propagates as that object (after step 9 the preserved ref stays written).

#### `backfill(worktree: str, base_branch: str, digest: str) -> list[str]`

Contract: stamps every unstamped commit of `base..HEAD` (excluding `origin/<base>`) with `D`; returns the pre-rewrite
shas of the commits that gained the trailer, oldest first. Commits before the first unstamped one keep their shas; from
there on each is recreated on its recreated parent with its tree, author and committer lines as they were; the branch
moves once, as a compare-and-swap. Nothing is reset, checked out or rebased, so the index and the working tree are
untouched. Sequence:

1. Resolves `base`, else `[]`.
2. `symbolic-ref -q HEAD`: a `GitError` is `[]`; `ref = out.strip()`.
3. `rev-parse --verify HEAD^{commit}` → `old_tip` (stripped).
4. Resolves `origin/<base>` → `excluded`.
5. `rev-list --reverse --topo-order --parents <old_tip> <excluded...> --` → `linear_range`; `None` is `[]`.
6. `cat-file commit <sha>` for every listed commit, oldest first, all before any write.
7. The first commit whose message is not `is_stamped`; none (an empty range included) is `[]`, nothing written.
8. `parent` = that commit's listed parent. For it and every later commit, in order: split it; if its message is not
   stamped, `message = with_trailer(message, D)` and its original sha is appended to the result; then inside
   `scratch.holding(rebuild_commit(headers, parent, message).encode("utf-8")) as path`,
   `parent = git.run([..., "hash-object", "-t", "commit", "-w", str(path)]).strip()`. A stamped commit after the first
   unstamped one is rebuilt with its message byte for byte (its sha changes because its parent did).
9. `update-ref -m <BACKFILL_REFLOG with D> <ref> <parent> <old_tip>`; a branch moved since step 3 makes git refuse,
   and that `GitError` propagates; returns the list.

A `GitError` of steps 3, 5, 6, 8 or 9 propagates as that object; the scratch file of a failing `hash-object` is still
released.

### 4.4 `DocsCommitService(git: GitPort, files: Files, scratch: Scratch, clock: Clock)` (edit)

Unchanged up to and including the `PartlyIgnoredDocumentsError` check (C4 §4.4 steps 1-5), except that the stripped
`base = required_base_branch(base_branch)` is now kept. Then, before the both-ignored return:

- `preserved = DocsBackfillService(...).retire_stale_branch(W, base, D, (S, P))`;
- `backfilled = ....backfill(W, base, D)` (after a retirement the range is empty, so it is `[]`).

Every return (both ignored; nothing staged and the branch carries `D`; committed) is `{"plan_hash": D, "backfilled":
backfilled, "documents_committed": ...}`, plus a fourth key `"preserved_ref": preserved` only when a branch was
retired. Because the backfill runs before `add`, drafts a role committed holding the documents themselves are stamped,
nothing is staged, and `log` then finds `D` instead of raising `UntaggedDocumentsError`. Documents git ignores still get
their drafts backfilled. The step's only `reset` is the retirement's `reset --hard -q <base>`, run only on a clean
worktree after the tip is preserved; it never runs `add -A`, `add .`, `--all`, `--amend`, `clean`, `push`, `rm`,
`restore`, `rebase`, `filter-branch`, `cherry-pick` or `checkout -f`.

Docstring (contract only, replacing "`backfilled` (always `[]`)"): `backfilled` lists the pre-rewrite shas of the
commits that gained the trailer, oldest first; `preserved_ref` is present only when a stale branch was preserved and
recreated at its base.

### 4.5 The probes on a branch with nothing to do

On a repository on `main` with `base` `main` and no `origin` (every existing `S` row, and the recorded
`the_step_runs_no_forbidden_git_verb_documents_only`), the nine calls after the two `check-ignore`s are, exactly:
resolves `main`; `symbolic-ref -q HEAD` (`refs/heads/main\n`); resolves `origin/main` (fails, exit 1);
`rev-list --parents HEAD ^main --` (`""`); resolves `main`; `symbolic-ref -q HEAD`; `rev-parse --verify HEAD^{commit}`
(the tip); resolves `origin/main` (fails); `rev-list --reverse --topo-order --parents <tip> ^main --` (`""`).
That is six distinct argvs, three of them asked twice; `docs_commit_answers.py` gains `probes(tip, worktree=WT)` (the
nine in order) and `on_main(tip, worktree=WT)` (their answers), and every existing `S` and `R` script that passes the
partly-ignored check gains them.

### 4.6 The deviation

Section `## The stale-branch ref and the scratch folder are named for unlit` in `docs/project/engine-deviations.md`,
in the file's shape:

- **`am`.** Preserves a stale branch at `refs/am/stale/<branch>/<sha8>-<stamp>` and writes rebuilt commits under a
  temporary folder named `agent-manager-docs-commit-...`.
- **`unlit`.** `refs/unlit/stale/<branch>/<sha8>-<stamp>` and `unlit-docs-commit-...`: the engine speaks as `unlit`
  (P3 §5).
- **Differs from.** The `stale_base` cases `a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` and
  `a_stale_branch_is_recreated_on_the_fetched_base` (their returned `preserved_ref` and observed refs) and the
  `docs_commit` cases `the_step_runs_no_forbidden_git_verb_unstamped_drafts` and
  `the_backfill_moves_the_ref_once_and_records_it_in_the_reflog` (the `hash-object` path in their recorded calls). The
  `unlit` pins are `U::test_the_stale_ref_names_the_branch_the_tip_and_the_time` and
  `TS::test_the_file_is_alone_in_a_folder_named_for_unlit` (full paths in the section).
- **Commit.** The sha of the commit that lands `stale_ref` (the implementer fills it in).
- **Milestone 5.** The replay must expect `refs/unlit/stale/` where the recordings say `refs/am/stale/`, also inside the
  `stale_branch_gate` warning that names the ref; the scratch path is masked in the recordings apart from its prefix.

No other deviation is decided: no defect was found in the code this card brings.

## 5. Tests

Whole results, whole `FakeGitPort.calls`, whole `FakeScratch.written` and `FakeClock.reads` are asserted. Fake shas are
40 hex characters, distinct per role (for example `"1" * 40` for the base tip, `"a" * 40`, `"b" * 40`, `"c" * 40` for
drafts A, B, C, and `"d" * 40`... for their rebuilds); `NOW = datetime(2026, 12, 3, 2, 7, 7, tzinfo=timezone.utc)`.
`docs_commit_answers.py` gains the argv builders `resolves(rev)`, `head_ref()`, `head_tip()`, `listing(excluded)`,
`ordered(tip, excluded)`, `cat(sha)`, `hashed(path)`, `moved(ref, new, old, digest)`, `dirty(spec, plan)`,
`preserve(ref, tip)`, `is_ancestor(base)`, `reset(target)`, and a `raw(tree, parent, author, committer, message,
extra_headers=())` builder of `cat-file commit` text; each with a one-line docstring, as the file's builders have.

### 5.1 Unit — `U` (add to `tests/modules/workflow/application/logic/test_docs_commit.py`)

- `test_whether_a_message_is_stamped`, table, ids: `the current hash`, `another plan's hash`, `a hash with trailing
  spaces`, `a malformed hash` (`zzz`), `an upper-case hash`, `a nine-character hash`, `an indented trailer`, `no space
  after the colon`, `an empty message`.
- `test_a_raw_commit_splits_at_its_first_blank_line`, table: headers and message; a message holding blank lines kept
  whole; a raw text with no blank line.
- `test_a_rebuilt_commit`, table, whole text: `the parent is replaced and every other header kept`, `a gpgsig header and
  its continuation lines are dropped`, `a gpgsig-sha256 header is dropped`, `a continuation of another header is kept`,
  `a root commit gains no parent`, `the message is carried byte for byte`.
- `test_a_linear_range`, table: empty → `[]`; two rows → pairs in order; blank lines skipped; a row with three tokens →
  `None`; a row with one token → `None`.
- `test_the_excluded_range` (with and without origin).
- `test_the_stale_ref_names_the_branch_the_tip_and_the_time`: `refs/heads/task-1`, a tip starting `7fc72f9f`, `NOW` →
  `refs/unlit/stale/task-1/7fc72f9f-20261203T020707Z`; `refs/heads/feat/x` keeps its slash.
- `test_the_backfill_reflog_message`.

### 5.2 Port, fake, adapter — `SC` and `TS` (new)

`SC::test_the_fake_holds_the_content_and_releases_it` (yields its path, `written` holds the bytes, journal hold then
release); `SC::test_the_fake_releases_when_the_block_raises` (the exception propagates as that object);
`SC::test_the_fake_journals_into_a_given_list` (the very list).

`TS::test_the_file_holds_exactly_the_content` (bytes with `\r\n` and `\xff` back as they are);
`TS::test_the_file_is_alone_in_a_folder_named_for_unlit` (under the given parent, folder name starts
`unlit-docs-commit-`, file name `commit`, nothing else in the folder); `TS::test_the_folder_is_removed_after_the_block`;
`TS::test_the_folder_is_removed_when_the_block_raises`; `TS::test_two_holdings_never_share_a_folder`;
`TS::test_without_a_parent_the_folder_is_in_the_system_temporary_folder` (under `tempfile.gettempdir()`).

### 5.3 Integration — `B` `test_docs_backfill_service.py` (new)

`test_backfill`, table (given: git answers; then: the result or the error, the whole calls, the scratch's `written`):

1. `unstamped drafts gain the current hash and the stamped one is rebuilt untouched` — A (unstamped, message ending in a
   `Co-Authored-By` block, a foreign author and dates with time zones), B (`Plan-Hash: 0123abcd`), C (unstamped): result
   `[A, C]`; three `hash-object`s; `written` is A rebuilt on the base with the trailer joining its `Co-Authored-By`
   block, B rebuilt on A' with its message byte for byte, C rebuilt on B' with the trailer; one `update-ref -m
   "docs_commit: backfill Plan-Hash <D>" refs/heads/task C' C` (am 508, 653);
2. `a branch with nothing unstamped is left exactly as it was`: `[]`, the calls end at the last `cat-file` (am 558);
3. `commits below the first unstamped keep their shas`: one `hash-object`, rebuilt on the stamped commit's original sha
   (am 574);
4. `a malformed plan hash does not count as stamped`: `draft\n\nPlan-Hash: zzz` gains `\nPlan-Hash: <D>\n` after it
   (am 673);
5. `a branch moved meanwhile makes the update-ref refuse`: `update-ref` raises `GitError` (exit 128, `cannot lock ref
   ... but expected ...`), that object propagates (am 690);
6. `a merge in range leaves the branch untouched`: a three-token row, `[]`, no `cat-file` (am 714);
7. `a root commit in range leaves the branch untouched`: a one-token row (am 732);
8. `an unresolvable base leaves the branch untouched`: one call (am 743);
9. `a detached head leaves the branch untouched`: two calls (am 754);
10. `commits reachable from origin base are never rewritten`: origin resolves; the `rev-list` argv carries
    `^origin/main`; only the task commit is listed and stamped (am 768);
11. `a signed commit is rewritten unsigned`: a `gpgsig` header with continuation lines is absent from `written`, its
    author line kept (am 787);
12. `an empty range writes nothing`;
13. `a failing hash-object propagates and its scratch file is released`.

`test_each_scratch_file_is_released_before_the_next_is_held`: `FakeScratch(journal=git.calls)` on row 1's answers;
the calls interleave `hold`, `hash-object`, `release` three times, then `update-ref`.

`test_retire_stale_branch`, table (then: the returned ref or `None`, the whole calls, `clock.reads`):

1. `a branch holding only an older plan's commits is preserved and recreated`: one commit stamped `11111111`, clean
   status: `refs/unlit/stale/task-1/<tip8>-20261203T020707Z`; `update-ref <stale> <tip>`, origin asked again (fails),
   `reset --hard -q main`; one clock read (am `test_stale_base.py` 139);
2. `a branch with some commits of this plan resumes untouched`: the newest commit carries `D`: `None` after one
   `cat-file`; no clock read (am 155);
3. `a dirty worktree keeps a stale branch as it is`: status `?? scratch.txt\n`: `None`, no `update-ref`, no clock read
   (am 170);
4. `a stale branch is recreated on the fetched base`: origin resolves both times, `merge-base --is-ancestor main
   origin/main` succeeds: `reset --hard -q origin/main`; `rev-list` carries `^origin/main` (am 184);
5. `a local base ahead of origin is the new base`: `merge-base` fails (exit 1): `reset --hard -q main`;
6. `an unstamped commit keeps the branch for the backfill`: `None`;
7. `a malformed hash keeps the branch`: `None`;
8. `this plan's hash inside a longer line does not keep the branch`: `x Plan-Hash: <D>` beside a valid other stamp:
   retired;
9. `an empty range retires nothing`; 10. `a merge in range retires nothing`; 11. `an unresolvable base retires
   nothing`; 12. `a detached head retires nothing`; 13. `a head outside refs/heads retires nothing`;
14. `a failing reset propagates after the tip is preserved`: the calls hold the `update-ref` of the stale ref.

### 5.4 Integration — `S` (edit `test_docs_commit_service.py`)

`DocsCommitService(git, files, FakeScratch(), FakeClock(NOW))` everywhere. Every existing `test_commit_documents` row
that passes the partly-ignored check gains `on_main` answers and the §4.5 probes in its expected calls, between the two
`check-ignore`s and what follows; `both ignored are hashed and neither added nor committed` now expects the two
`check-ignore`s and the probes, still no `add`, `commit` or `log`. The result-keys assertion becomes `list(outcome) ==
list(then)` (the order of the expected dict, a fourth key included). New rows:

- `drafts on the branch are backfilled before the documents are committed`: the drafts of `B` row 1, result
  `backfilled == [A, C]`, the calls the recording's `unstamped_drafts` case holds (am 322 `unstamped_drafts`, 508);
- `drafts that already hold the documents are stamped instead of raising`: one unstamped draft; `diff --cached` `""`;
  `log` (asked after the `update-ref`) carries `D`: `{backfilled: [draft], documents_committed: True}` (am 588);
- `ignored documents still get their drafts backfilled`: both ignored, the drafts of row 1:
  `{backfilled: [A, C], documents_committed: False}`, no `add` (am 873);
- `a stale branch is retired before the documents are committed`: the result's fourth key `preserved_ref`; the
  backfill then reads the base tip as `HEAD` (a sequence answer) and an empty range;
- `a refused backfill update-ref propagates before any add` (am 690).

`test_the_step_runs_no_forbidden_git_verb` keeps every assertion over every row and gains the `unstamped_drafts` row
(am 322 `unstamped_drafts`) and the non-vacuity check `any("update-ref" in argv ...)`. The retirement row is the one row
holding `reset`: the test asserts the only `reset` argv over all rows is `[..., "reset", "--hard", "-q", <base>]`
preceded in the same row by the stale ref's `update-ref`, and every other forbidden verb stays forbidden everywhere.

`test_a_second_call_after_a_backfill_is_a_no_op` (am 637): one service, two calls; the second listing is all stamped
and nothing is staged; the second result is `{backfilled: [], documents_committed: True}`, no second `update-ref`.

### 5.5 Git tier — `G` (edit `test_git_cli.py`, `repos.py`)

`repos.py` gains `commit_object(folder, tree, parent, author, committer, message, extra_headers=()) -> str` (writes the
raw commit text to a file in the test's `tmp_path`, outside the repository, runs `hash-object -t commit -w` on it and
returns the sha, as `am`'s signed-commit test does: authors, committers, dates and time zones are chosen literally, and
no environment variable is set, since `GitCli` takes none) and `drafts(root, tmp) -> dict[str, str]` (`task` off
`main`: A, B, C as in `B` row 1, each a `commit_object` of a tree holding its file, `refs/heads/task` moved to C).

`DOCS_COMMIT_COMMANDS` gains rows, ids:

- `rev-parse verify quiet of a base that does not exist fails with exit 1`;
- `symbolic-ref of a branch prints its ref`; `symbolic-ref of a detached head fails with exit 1`;
- `rev-list parents lists the task commits newest first with their parent`;
- `rev-list reverse topo-order parents lists them oldest first`;
- `rev-list parents of a range holding a merge prints a row with two parents`;
- `rev-list parents of an orphan branch prints a root row`;
- `rev-list parents excluding origin main leaves out what origin holds`;
- `cat-file commit prints the headers and the message verbatim` (author and committer with their time zones);
- `cat-file commit of a signed commit prints its gpgsig header and continuation lines`;
- `hash-object of a rebuilt commit keeps its tree and identity and git reads its trailers` (the text written literally:
  `%(trailers:key=Plan-Hash,valueonly)` is `D`, `Co-Authored-By` still parsed, `%an%ae%ad%cn%ce%cd` as the original's)
  (am 508);
- `update-ref with a message and the old tip moves the branch once and writes the reflog line` (am 653);
- `update-ref with an old tip the branch has moved from fails` (`but expected`) (am 690);
- `update-ref to a commit of the same tree leaves the index and the worktree as they were` (a staged and an edited file;
  `status --porcelain --untracked-files=all` unchanged) (am 612);
- `status porcelain excluding the untracked documents prints nothing`; `status porcelain excluding the documents prints
  another untracked file`;
- `reset hard to the base after preserving the tip keeps the tip at the stale ref` (am `test_stale_base.py` 139).

The stale-base table's `merge-base` rows already prove `merge-base --is-ancestor` (exit 0 and exit 1); the map names
them.

### 5.6 Seam replay — `R` (edit `test_docs_commit_replay.py`)

Sets: `PURE` 9, `REFUSED` 16, `RETURNED` 1 (unchanged), a new `CALLED` 4, and `REAL` 30 (the 15 of card `3429c885`
still left and the 15 cases of this card that record no calls). `LATER` is removed.
`test_every_recorded_docs_commit_case_is_mapped` asserts `[9, 16, 1, 4, 30]`, the union equal to the 60 ids, and in
addition that every `CALLED` case recorded a non-empty `all_git_calls`.

`CALLED`: `the_step_runs_no_forbidden_git_verb_documents_only`, `the_step_runs_no_forbidden_git_verb_unstamped_drafts`,
`the_backfill_moves_the_ref_once_and_records_it_in_the_reflog`, `ignored_documents_run_no_add_and_no_commit`.
`test_a_called_case_runs_the_calls_am_recorded`, over `CALLED`: the case's documents in `FakeFiles` as now; a
`FakeGitPort` scripted per case with what the real repository answered (on main for the first and last, with the
drafts A=`<sha:19>`, B=`<sha:21>`, C=`<sha:20>` for the middle two, rewritten tip `<sha:22>`); each `<sha:N>` stands for
`f"{N:040d}"`, and the recorded `hash-object` path for `FakeScratch`'s path. Asserted: the answer equals the recorded
`returned` with that substitution, and `git.calls` equals the recorded `all_git_calls` with `<case>` expanded and that
substitution. The reflog the third case observes is proved by `G`.

`test_a_returned_case_answers_what_am_recorded` scripts the §4.5 probes too; its answer is unchanged.

## 6. The maps

### 6.1 `test_docs_commit.md`

- Header keeps "Cards `3429c885` and `9f7e3355`"; abbreviations gain `B`, `SC`, `TS`.
- Findings: Finding 1 also names `B` (the backfill and the retirement are proved in the same two halves). Finding 2 is
  replaced by: **A commit whose raw object is not UTF-8 text** makes `cat-file`'s decoding raise
  `UnicodeDecodeError` out of the step, as in `am`; no test pins it. Milestone 5, the maintainer's call.
- "Where each name went": `_is_stamped`, `_split_commit`, `_SIGNATURE_HEADERS`, `_rebuild_commit` → `is_stamped`,
  `split_commit`, `rebuild_commit` in `logic/docs_commit.py`; `_resolves`, `_git_ok` → `DocsBackfillService`'s handling
  of a `GitError` as "no"; `_preserved` → `DocsCommitService`'s fourth key; `_backfill`, `_retire_stale_branch` →
  `DocsBackfillService(git, scratch, clock).backfill` / `.retire_stale_branch`; the `tempfile` folder → `Scratch`,
  `TempScratch`; `OTHER_HASH`, `DRAFT_AUTHOR`, `_task_branch`, `_commit_file`, `_drafts_scenario`, `_identity` →
  `docs_commit_answers.py` builders and `repos.py`'s `commit_object` and `drafts`; `_rev`, `_range`, `_digest` → `G`'s
  observers and `B`'s literal shas.
- Rows l. 508, 558, 574, 588, 612, 637, 653, 673, 690, 714, 732, 743, 754, 768, 787, 873: `reshaped`, each naming its
  `B` row, `S` row or test, and `G` row of §5.3-§5.5, note "proved in two halves (Finding 1)". Row l. 322: the note
  becomes "both parameters: `[drafts on the branch are backfilled before the documents are committed]` is
  `unstamped_drafts`". Rows citing `[both ignored are hashed and neither added nor committed]` keep it (its id is
  unchanged); the l. 860 note becomes "no `add` and no `commit`; the calls are the two check-ignores and the probes".
- Added: the `U`, `SC`, `TS` tests, `B` rows 12-13 and retirement rows 5-14, `S`'s retirement row,
  `test_each_scratch_file_is_released_before_the_next_is_held`.

### 6.2 `test_stale_base.md`

Rows l. 139, 155, 170, 184 `reshaped`, naming `B::test_retire_stale_branch[...]` rows 1-4, `S::test_commit_documents[a
stale branch is retired before the documents are committed]` (l. 139), and the `G` rows (status with excludes, reset
after preserving, the stale-base table's `merge-base` rows for l. 184); note "proved in two halves (Finding 1); the ref
is `refs/unlit/stale/` ([engine-deviations.md](../engine-deviations.md))". "Where each name went": `_documents`,
`_commit_documents`, `repo` → `write_documents`, `init_repo` of `repos.py` and `S`'s table. Abbreviations gain `B`.

### 6.3 `steps_seam_docs_commit.md`

Source line names cards `3429c885` and `9f7e3355`. Finding 2 is removed (the returned case now scripts the probes); the
meta-test sentence names the five sets with their new counts. Rows: the four `CALLED` cases `replayed`,
`R::test_a_called_case_runs_the_calls_am_recorded[<id>]` (the reflog case's note: "the reflog: `G` `[update-ref with a
message ...]`"); the 15 other cases of this card `left`, "real repositories (Finding 1); proved by the tests named",
each naming the `B`/`S`/`G` tests of its `am` test; the returned case's note drops "(Finding 2)".

### 6.4 `steps_seam_stale_base.md`

The 4 retirement rows stay `left` ("real repositories (Finding 1); proved by the tests named"), now naming the tests of
§6.2, plus "the recorded ref is `refs/am/stale/` (deviation)".

## 7. Out of scope

- Wiring `TempScratch`, `SystemClock` and the services into a controller use case (the subtask walk, S6) and anything of
  milestone 5 (`runs`, the outer replay).
- The integrate step (card 03.4.1.6), `stale_branch_gate` (already in `gates.py`, untouched), `review`'s own range
  check.
- Changing `GitPort`, `Files`, `GitCli` or `FakeGitPort`.
- Replaying the 4 retirement cases of `stale_base` or the real-repository `docs_commit` cases on real git: they record
  repository states, not calls (Finding 1 of each map).
- The two partly-ignored cases that record calls (`only_one_ignored_document_raises_before_any_add_*`): card
  `3429c885`'s rows, unchanged.

## 8. Risks for the planner

- `FakeGitPort` keys answers by whole argv: `symbolic-ref`, "resolves `main`" and "resolves `origin/main`" are asked
  twice, `rev-parse --verify HEAD^{commit}` twice with different answers after a retirement (use a sequence answer).
- The `status` exclude pathspecs with the documents in an untracked folder: the git row of §5.5 pins that git prints
  nothing, which the retirement depends on.
- `with_trailer` joins a `Plan-Hash: zzz` last paragraph as a trailer block; the expected text of `B` row 4 follows from
  that rule, not from a guess.
- Adding the probes to every existing row is the largest edit; build the expected lists from `probes()` so each row
  reads as before plus one splice.
- Test ids: no commas, and the map cells cite them verbatim.
