# AUD.2.1 audit: the domain-correctness axis

Card `5fa6d32a`, the first subtask of story S2 ("The audit axes", card `a029a95d`) of the audit milestone (card
`c2ae8a53`, "Audits: three axes, three meta-tests, and a run of them when a milestone finishes"). The audit milestone
has no design document under `docs/superpowers/specs/`: its design is the milestone card's description, cited below as
"milestone, ¶ n" (paragraphs counted from the top of that description, read with `brd show c2ae8a53`). The engine's
design, cited as "engine design l. n", is `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`.

This card writes two markdown files and nothing else:

- `.claude/skills/audit/dimensions/domain-correctness/CHECKLIST.md`
- `.claude/skills/audit/dimensions/domain-correctness/examples.md`

It changes no code and no test: nothing under `unlit/`, `tests/`, `pyproject.toml`, `architecture/` or the profile.

"Nomica's model" is `/home/mtts/Code/nomica/.claude/skills/audit/dimensions/domain-correctness/{CHECKLIST.md,examples.md}`.
It is read, never edited.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| The suite is modelled on Nomica's, cut down to what `xarch` and the tests cannot do | milestone ¶ 1; card |
| What `xarch` can enforce, `xarch` enforces; no axis repeats a profile check | milestone ¶ 2; card |
| Each axis is `.claude/skills/audit/dimensions/<axis>/CHECKLIST.md` with Nomica's frontmatter | milestone ¶ 3 |
| domain-correctness is judgment, scopes diff and unit; its six checks are unguarded-transition, mutation-no-save, duplicate-side-effect, stop-not-honoured, half-state-on-interrupt, cross-lane-coupling | milestone ¶ 3, item 1; card |
| Nomica's access-tenancy, runtime-coherence and usability axes are out of scope | milestone, "Out of scope" |
| Exactly-once resume is one of the risky mechanisms the engine must keep | engine design l. 47, l. 265 |
| Milestone 5 (`runs`: run, resume, pause, cancel, reset, integration, comments) is where most of what this axis guards lands | engine design l. 147, l. 175 |
| An obvious, fixable issue is fixed even when that deviates from `am`; deviations are listed in `docs/project/engine-deviations.md` | card |
| Files live under `.claude/skills/audit/`; add them with `git add -f` only if git ignores them, and say so in the commit | card |
| Prose is plain and short; a checklist states a failure class, the checks with ids, how each is detected, and a real example from this repository where one exists | card |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` stay green | card |
| Never edit `tests/scenario/`, the profile, a guard, `/home/mtts/Code/agent-manager-pin`, Nomica, or `~/.local` | card |

## 2. What the reader of the checklist must be able to do

The reader is an agent the audit workflow (a later card) hands this checklist together with a diff or a module. After
reading `CHECKLIST.md` (and, when unsure, `examples.md`) it must be able to, for each of DC1 to DC6:

1. tell from a file's path whether the check applies (the `applies-to` glob);
2. know what to look for in the code, with the concrete names of this repository (classes, files, tests) as anchors;
3. confirm or reject a suspected finding by a stated procedure (a trace, a test to read or run), not by impression;
4. know what is not a finding, so a sound mechanism is not reported;
5. know the severity to give a confirmed finding.

## 3. `CHECKLIST.md`

### 3.1 Frontmatter

YAML between `---` lines, keys in this order:

- `name: domain-correctness`
- `description:` one sentence naming the failure class: a run, story or card reaches a state the engine never
  sanctioned, loses a state change, repeats a side effect, ignores a stop, is left half-done by an interruption, or
  reaches into another lane, on a path other than the happy one (retry, resume, pause, cancel, crash).
- `principle:` one sentence: every state the engine records is reached by a guarded transition, written before it is
  relied on, done once however often the step is retried or resumed, and left readable to the next resume whatever
  interrupts it.
- `standards:` a list of this repository's documents the checks lean on: `docs/project/engine-deviations.md`,
  `docs/project/engine-test-map/README.md`, `docs/project/domain.md`, `docs/project/architecture.md`. Each listed path
  must exist.
- `checks:` six one-line flow mappings, exactly:

```yaml
checks:
  - {id: DC1, name: unguarded-transition, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
  - {id: DC2, name: mutation-no-save, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
  - {id: DC3, name: duplicate-side-effect, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
  - {id: DC4, name: stop-not-honoured, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
  - {id: DC5, name: half-state-on-interrupt, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
  - {id: DC6, name: cross-lane-coupling, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
```

No `was`, `sweep`, `procedure` or `guard` key: `was` and `sweep`/`procedure` refer to Nomica's history and unit
sweeps, and no check of this axis has a guard (none is mechanical; section 3.4). The frontmatter must parse as YAML
(`yaml.safe_load`) into a mapping with exactly the keys `name`, `description`, `principle`, `standards`, `checks`.

### 3.2 Body, opening

- `# domain-correctness`
- `**Principle:**` and the principle sentence.
- One paragraph, "Why it matters": the engine runs for hours, is paused, cancelled, killed and resumed, and retries
  busy writes; a rule that holds only on the happy path breaks on exactly those paths, and the damage (a duplicate
  commit or board comment, a run that will not resume, a lease that goes stale under a live run) is seen late and by
  the owner. It names how this axis differs from the others: `xarch` holds where code lives and what it imports;
  test-quality (card AUD.2.2) asks whether a test can fail; parity (card AUD.2.2) asks whether `unlit` does what `am`
  did. This axis asks whether the engine's own state stays true when the run does not go straight through.
- One short paragraph, "How to read a finding here": a suspected finding is confirmed only by a trace through the code
  (named file and line) or by a test that shows the behaviour; a finding with a test that already proves the opposite is
  rejected. A fixed finding becomes a test (milestone ¶ 5, item 2).

### 3.3 One section per check

Each check is a `### DCn name` section, in id order, with these parts in this order:

1. one or two sentences stating the failure;
2. `**Detection:** judgment`;
3. `**Look for:**` what to look for, with this repository's names;
4. `**Confirm by:**` the procedure that turns a suspicion into a finding;
5. `**Severity:**`;
6. `**Not a finding:**` the carve-outs;
7. `**Example:**` a pointer to the matching section of `examples.md`.

Required content per check:

**DC1 unguarded-transition.** A run, story, subtask, phase or card changes status without the check that says from
which states it may. Look for: a write of a status or a terminal marker (`record_run`, `record_story`,
`record_subtask`, `record_phase`, `record_attempt` on `DbRunStore`; a board status change through the `board`
contract; canceled spelled two ways, `unlit/kernel/logic/canceled.py`) whose caller never reads the current status
first. Confirm by: naming a reachable path that takes the entity from a state it must not leave (a terminal one, or one
another holder owns) and showing no code on that path refuses it. Not a finding: a write under a held lease whose fence
already refuses a foreign holder (`DbRunStore` binds the lease token; `test_a_lease_fences_its_store_only_while_it_is_held`
in `tests/modules/runstore/adapters/test_live_control.py`); a projection rebuilt from events, which records what
happened rather than deciding it. Severity: high when a live entrypoint (a CLI command, the run loop) reaches it, medium
otherwise.

**DC2 mutation-no-save.** A state change is made in memory and never written, so a resume reads the old state. Look
for: a value object or row copy changed with `dataclasses.replace` or a new instance whose result is not passed to a
`record_*`, `save_checkpoint`, `enqueue_comment` or other store write on the same path; a write submitted to the
writer thread whose result or error nobody awaits. Confirm by: following the changed value to the end of the function
and its callers; no write means a finding. Not a finding: a value built only to be shown (`status`, `runs`, `watch`,
`logs` read sides in `unlit/modules/runstore/application/services/`). Severity: high (silent).

**DC3 duplicate-side-effect.** A retry or a resume repeats an effect that must happen once: an event or row, a lease
event, a git commit, a board comment, a merge. Look for: an effect with no key that ties a second attempt to the first
(the outbox's `(project_id, key)` pair in `DbOutbox.enqueue_comment`, the run's `run_seq`, a checkpoint, a lease token); a key minted per attempt rather than
once before the effect; `BusyRetry` around a block that does more than one transaction. Confirm by: tracing what a
second identical call does, or by the test that runs it twice. Not a finding: a write `BusyRetry` re-runs whole inside
one transaction (`test_a_busy_re_run_of_a_record_writes_one_event_and_one_row`,
`test_a_busy_re_run_of_take_lease_commits_one_event_and_every_claim`); an outbox enqueue of a key already queued or
posted (`test_enqueue_comment_queues_a_key_once_without_committing`, `test_enqueuing_a_posted_key_again_leaves_it_posted`).
It must name the `am` behaviours still to come that this check guards: the detached child that adopts the lease
(`docs/project/engine-test-map/test_cli.md:661`) and a resume refused on a changed workflow as a checkpoint mismatch
(`test_cli.md:480`), both left for milestone 5. Severity: high when the effect leaves the machine (a commit, a merge, a
board comment); medium inside the store.

**DC4 stop-not-honoured.** A loop, phase or wait that does not look at the stop signal, so a pause or cancel lands late
or never. Look for: a `while` or polling loop, a `sleep`, a subprocess wait or a blocking database call in the run's
event loop that neither checks `StopSignal` (`unlit/kernel/stop.py`) nor runs under `LiveControl.controlled`
(`unlit/modules/runstore/adapters/live_control.py`); a blocking call on the event loop thread that stalls the watcher.
Confirm by: naming the longest stretch between two looks at the signal on that path and showing it is unbounded or
longer than the control poll. Not a finding: a step the design makes atomic (a transaction, a commit) that the stop is
applied after; the watcher's own loop in `LiveControl.watch`. Severity: high when cancel cannot land at all, medium when
it lands late.

**DC5 half-state-on-interrupt.** A timeout, signal, exception or crash leaves a worktree, branch, lease, claim,
transaction or card state the next resume cannot read or must repair by hand. Look for: a multi-step change (event then
row, claims then lease, branch then card) with no transaction, no ordering that leaves a readable state at each step,
or no cleanup in `finally`/`__exit__`; a background thread that can die silently (the heartbeat); a cleanup that can
replace the original error. Confirm by: naming the step after which an interruption leaves the bad state and what the
next `resume` or `status` then reads; a test that kills or fails at that step settles it. Not a finding: a state the
next run reads and repairs by design (a stale lease taken over, `test_a_lease_takes_over_a_holder_that_is_stale_at_its_own_clock`;
an abandoned store whose events still replay). Severity: high.

**DC6 cross-lane-coupling.** A story lane reads or writes another lane's state (its worktree, branch, checkpoint,
claims, card) outside the merged-base path. Look for: a function given a story or card id that reaches state keyed by
another id; a path or branch name built from a sibling's id; a shared mutable object passed to two lanes. Confirm by:
showing two lanes running at once can change each other's result. Not a finding: reading the merged base, which is the
sanctioned channel between lanes; the claim check that refuses a key another live run holds
(`test_a_lease_refuses_a_key_another_live_run_claims`). It must say plainly that no lane code exists yet (it comes with
milestone 5, engine design l. 175), so today the check mostly reads diffs. Severity: high.

### 3.4 What this axis leaves to `xarch` and the tests

A closing section lists what a reader must not report here, because something else already holds it: placement, imports
and allowed libraries (`xarch check --strict`); a missing test for a test-map row and an unclosed map finding (the
meta-tests of story S1); wall-clock assertions (the S1 meta-test). It states that none of DC1 to DC6 is mechanical, so
none names a guard.

Every class, function, file and test named in `CHECKLIST.md` must exist in the tree at the time of writing; a name that
does not exist is a defect of this card.

## 4. `examples.md`

`# domain-correctness — examples`, then one `## DCn name` section per check, in id order. Each real example gives:
what went wrong, the file (path, and the function or class), the fix, and the test that now proves it. Examples of
behaviour that was already right are marked "positive" and say what to copy.

| Check | Example | File | Fix | Proof |
|---|---|---|---|---|
| DC1 | none recorded | — | — | a short sketch with real names, labelled "sketch, not a recorded finding": a `record_story` that marks a story done with no read of its current status |
| DC2 | none recorded | — | — | a sketch, labelled as such: a checkpoint value built and never passed to `save_checkpoint` |
| DC3 | positive: a busy re-run writes one event | `unlit/modules/runstore/adapters/db_run_store.py` | each `record_*` and `take_lease` is one transaction `BusyRetry` re-runs whole | `test_a_busy_re_run_of_a_record_writes_one_event_and_one_row`, `test_a_busy_re_run_of_take_lease_commits_one_event_and_every_claim` (`tests/modules/runstore/adapters/test_db_run_store.py`) |
| DC3 | positive: a board comment is queued once per key | `unlit/modules/runstore/adapters/db_outbox.py` (`enqueue_comment`) | key-based insert; a posted key stays posted | `test_enqueue_comment_queues_a_key_once_without_committing`, `test_enqueuing_a_posted_key_again_leaves_it_posted` (`tests/modules/runstore/adapters/test_db_outbox.py`) |
| DC3 | to come: lease adoption and checkpoint mismatch on resume | `docs/project/engine-test-map/test_cli.md:661`, `:480` | left for milestone 5; the store half exists | `test_an_adopting_lease_refuses_a_token_that_no_longer_holds_the_run` (`tests/modules/runstore/adapters/test_live_control.py`) |
| DC4 | `test_control.md` Finding 12: `apply_pending` and the window close ran on the event loop, so a busy database stalled the run's own tasks | `unlit/modules/runstore/adapters/live_control.py` (`LiveControl.watch`, `controlled`) | every database call in a worker thread (`asyncio.to_thread`), order kept: request then mark each row, watcher stopped, window closed, one final sweep | `test_controls_touch_the_database_off_the_event_loop_thread` |
| DC4 | `test_contention.md` Finding 3: a 30 s SQLite busy wait blocked the single writer, so a queued heartbeat landed late against `LEASE_STALE_SECONDS = 30` | `unlit/modules/runstore/adapters/` (writer connection), deviation "The writer's busy timeout is 250 ms" in `docs/project/engine-deviations.md` | `WRITER_BUSY_TIMEOUT_SECONDS = 0.25`, the retries do the waiting (commit `78fa7bf`) | `test_a_foreign_hold_ends_in_exactly_one_write[won-by-a-retry]`, `[past-the-budget]` (`tests/soak/runstore/test_contention.py`) |
| DC5 | `test_writer.md` Finding 6: a failed `COMMIT` left the transaction open, because `immediate` committed outside its `try` | `unlit/infra/sql/transactions.py` (`immediate`) | commit inside the `try`, roll back on failure | `test_immediate_rolls_back_when_the_commit_itself_fails` (`tests/modules/runstore/adapters/test_runs_database.py`), `test_a_failure_outside_every_savepoint_fails_the_whole_batch` (`test_db_run_store.py`) |
| DC5 | `test_control.md` Finding 11: a heartbeat error other than busy ended the heartbeat thread silently, so the lease went stale under a live run | `unlit/modules/runstore/adapters/live_control.py` (`Lease`) | log it naming the token and keep beating; only `LeaseLostError` ends the thread | `test_a_raw_error_is_logged_and_the_next_beat_moves_the_heartbeat` |
| DC5 | positive, lease exit order (`test_control.md` Finding 8): claims are released while the lease row still stands, then the lease | `live_control.py` (`Lease.__exit__`) | — | `test_lease_exit_releases_claims_while_the_lease_still_stands_then_the_lease` |
| DC5 | positive: a writer killed between the event insert and the row write leaves no partial write | `tests/soak/runstore/test_contention.py` | — | `test_a_writer_killed_between_event_insert_and_row_write_leaves_no_partial_write`, `test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq` |
| DC5 | `test_checkpoints.md` Finding 3: a checkpoint naming no project row is refused and left for the caller to roll back | `unlit/modules/runstore/adapters/db_checkpoints.py` | foreign key enforced | `test_insert_checkpoint_refuses_a_project_with_no_row` (`tests/modules/runstore/adapters/test_db_checkpoints.py`) |
| DC6 | none recorded | — | — | a sketch, labelled as such, or a one-line "no lane code yet (milestone 5)" |

The writer re-checks every file path, function and test name against the tree before citing it, and quotes finding
numbers from the map files, not from this table. A name that cannot be found is dropped, not guessed.

The card's phrases "exactly-once adoption", "checkpoint mismatch" and "the failed-COMMIT and lease-entry findings of the
milestone 2 review" map to the rows above: adoption and checkpoint mismatch are `test_cli.md:661` and `:480` (left for
milestone 5) with the store-side adoption test; failed-COMMIT is `test_writer.md` Finding 6; lease entry and exit are
`test_control.md` Findings 8 and 11 and `test_a_lease_refuses_a_live_holder_and_leaves_no_trace`.

## 5. Error paths

- `.claude/` ignored by git: `git check-ignore -v .claude/skills/audit/dimensions/domain-correctness/CHECKLIST.md`
  printed nothing when this spec was written, so plain `git add` works. If it prints a rule, use `git add -f` and say so
  in the commit message.
- A cited name missing from the tree: drop or correct the citation; never cite a test that does not exist.
- A gate turns red: the change is markdown outside `unlit/` and `tests/`, so a red gate means something else changed;
  stop and report it rather than editing code or tests.

## 6. Proof

No new automated test. The files are agent instructions, not code; the meta-tests of story S1 cover the test maps, not
the checklists, and a test that pins prose would fail on every rewording with no failure story (test-quality, card
AUD.2.2). The proof is a list of checks run by hand and the three gates.

| # | Check | How | Why this and not a test |
|---|---|---|---|
| P1 | Frontmatter parses and has the exact keys and six checks with ids DC1 to DC6, the six names, `detection: judgment`, `scopes: [diff, unit]`, the `applies-to` glob | `uv run python -c` with `yaml.safe_load` on the text between the first two `---` lines, asserting the keys and values of section 3.1 | one-off shape check; a standing test of skill files is not in this milestone's scope |
| P2 | Each `standards` path exists | `ls` each path | one-off |
| P3 | Every backticked test name in both files exists | `grep -rn "def <name>\b" tests` for each (strip a `[row]` suffix) | one-off; guards against citing invented tests |
| P4 | Every backticked `unlit/...` path and class exists | `ls`, `grep -rn "class <Name>\|def <name>" unlit` | one-off |
| P5 | Body has one `### DCn name` section per check, in order, each with the seven parts of section 3.3 | `grep -n "^### DC" CHECKLIST.md` and read | one-off |
| P6 | `examples.md` has one `## DCn name` section per check, in order; each sketch is labelled as a sketch | `grep -n "^## DC" examples.md` and read | one-off |
| G1 | `uv run pytest -q` green | gate | unchanged suite, run because every card leaves the gates green |
| G2 | `uv run ruff check` green | gate | as G1 |
| G3 | `uv run xarch check --strict` green | gate | as G1; markdown outside `unlit/` is not in its scope |

## 7. Out of scope

- The test-quality and parity checklists (card AUD.2.2, `baa3ac9e`).
- The three meta-tests in `tests/architecture/` (story S1).
- The audit workflow `.claude/workflows/audit.js`, `SKILL.md`, and the trigger rule in `CLAUDE.md` and memory (later
  cards of the milestone).
- Fixing any finding this checklist would raise in today's code; a finding found while writing is reported in the
  result note, not fixed here.
- Nomica's `unit/` sweep procedures and its DC4 unsafe-retry-write and DC5 notification-trigger-gap checks, which have
  no counterpart here (DC3 covers retries at every ring).
- Any edit to Nomica, `tests/scenario/`, the profile, a guard, `/home/mtts/Code/agent-manager-pin`, or `~/.local`.

## 8. For the planner

One task: write both files and run P1 to P6 and G1 to G3. Splitting `CHECKLIST.md` from `examples.md` gives no reviewer
a reason to reject one and approve the other, since the checklist points into the examples. The commit adds the two
files only (with `-f` only if section 5 says so) and ends with the attribution lines the session gives.
