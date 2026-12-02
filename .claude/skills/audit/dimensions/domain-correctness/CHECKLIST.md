---
name: domain-correctness
description: Audit that the engine's state stays true off the happy path — the failure class where a run, story or card reaches a state the engine never sanctioned, loses a state change, repeats a side effect, ignores a stop, is left half-done by an interruption, or reaches into another lane, on a retry, resume, pause, cancel or crash.
principle: Every state the engine records is reached by a guarded transition, written before it is relied on, done once however often the step is retried or resumed, and left readable to the next resume whatever interrupts it.
standards: [docs/project/engine-deviations.md, docs/project/engine-test-map/README.md, docs/project/domain.md, docs/project/architecture.md]
checks:
  - {id: DC1, name: unguarded-transition, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
  - {id: DC2, name: mutation-no-save, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
  - {id: DC3, name: duplicate-side-effect, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
  - {id: DC4, name: stop-not-honoured, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
  - {id: DC5, name: half-state-on-interrupt, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
  - {id: DC6, name: cross-lane-coupling, detection: judgment, scopes: [diff, unit], applies-to: 'unlit/modules/{runs,runstore,workflow,harness}/**'}
---

# domain-correctness

**Principle:** every state the engine records is reached by a guarded transition, written before it is relied on, done
once however often the step is retried or resumed, and left readable to the next resume whatever interrupts it.

Why it matters: the engine runs for hours, is paused, cancelled, killed and resumed, and retries busy writes. A rule
that holds only on the happy path breaks on exactly those paths, and the damage (a duplicate commit or board comment, a
run that will not resume, a lease that goes stale under a live run) is seen late, and by the owner. This axis is not
the others: `xarch` holds where code lives and what it imports; test-quality (card AUD.2.2) asks whether a test can
fail; parity (card AUD.2.2) asks whether `unlit` does what `am` did. This axis asks whether the engine's own state stays
true when the run does not go straight through.

How to read a finding here: a suspected finding is confirmed only by a trace through the code (a named file and line)
or by a test that shows the behaviour. A suspicion that a test already proves wrong is rejected, and the test is cited.
A finding that is fixed becomes a test.

### DC1 unguarded-transition

A run, story, subtask, phase or card changes status without the check that says from which states it may. It can then
leave a terminal state (`done`, `failed`, `canceled`) or take one another holder owns.

**Detection:** judgment

**Look for:** a write of a status or a terminal marker whose caller never reads the current status first: `record_run`,
`record_story`, `record_subtask`, `record_phase` or `record_attempt` on `DbRunStore`
(`unlit/modules/runstore/adapters/db_run_store.py`); a board status change through the `board` contract
(`docs/project/board-contract.md`); a status compared by string where canceled is spelled two ways (`CANCELED`,
`LEGACY_CANCELED` and `is_canceled` in `unlit/kernel/logic/canceled.py`).

**Confirm by:** naming a reachable path that takes the entity from a state it must not leave (a terminal one, or one
another holder owns) and showing that no code on that path refuses it.

**Severity:** high when a live entrypoint (a CLI command, the run loop) reaches it; medium otherwise.

**Not a finding:** a write under a held lease whose fence already refuses a foreign holder (`DbRunStore` binds the lease
token; `test_a_lease_fences_its_store_only_while_it_is_held` in `tests/modules/runstore/adapters/test_live_control.py`);
a projection rebuilt from events, which records what happened rather than deciding it.

**Example:** `examples.md`, section DC1 unguarded-transition.

### DC2 mutation-no-save

A state change is made in memory and never written, so a resume reads the old state and the caller believes it
succeeded.

**Detection:** judgment

**Look for:** a run-state model (`Run`, `StoryRun` and the others in `unlit/modules/runs/domain/models.py`) or a row
copy changed with `model_copy(update=...)`, `dataclasses.replace` or a new instance, whose result is not passed to a
`record_*`, `save_checkpoint`, `enqueue_comment` or other store write on the same path; a write submitted to the
writer thread whose result or error nobody awaits.

**Confirm by:** following the changed value to the end of the function and through its callers. No write on any path
means a finding.

**Severity:** high: the failure is silent.

**Not a finding:** a value built only to be shown, as the read sides of `status`, `runs`, `watch` and `logs` do in
`unlit/modules/runstore/application/services/`.

**Example:** `examples.md`, section DC2 mutation-no-save.

### DC3 duplicate-side-effect

A retry or a resume repeats an effect that must happen once: an event or row, a lease event, a git commit, a board
comment, a merge.

**Detection:** judgment

**Look for:** an effect with no key that ties a second attempt to the first (the outbox's `(project_id, key)` pair in
`DbOutbox.enqueue_comment`, the run's `run_seq`, a checkpoint, a lease token); a key minted per attempt rather than once
before the effect; `BusyRetry` (`unlit/modules/runstore/adapters/busy_retry.py`) around a block that does more than one
transaction.

**Confirm by:** tracing what a second identical call does, or reading the test that runs it twice.

**Severity:** high when the effect leaves the machine (a commit, a merge, a board comment); medium inside the store.

**Not a finding:** a write `BusyRetry` re-runs whole inside one transaction
(`test_a_busy_re_run_of_a_record_writes_one_event_and_one_row`,
`test_a_busy_re_run_of_take_lease_commits_one_event_and_every_claim`); an outbox enqueue of a key already queued or
posted (`test_enqueue_comment_queues_a_key_once_without_committing`, `test_enqueuing_a_posted_key_again_leaves_it_posted`).

Still to come, and guarded by this check when it lands: the detached child that adopts the lease
(`docs/project/engine-test-map/test_cli.md:661`) and a resume refused on a changed workflow as a checkpoint mismatch
(`docs/project/engine-test-map/test_cli.md:480`). Both are left for milestone 5.

**Example:** `examples.md`, section DC3 duplicate-side-effect.

### DC4 stop-not-honoured

A loop, phase or wait that does not look at the stop signal, so a pause or cancel lands late or never.

**Detection:** judgment

**Look for:** a `while` or polling loop, a `sleep`, a subprocess wait or a blocking database call in the run's event
loop that neither checks `StopSignal` (`unlit/kernel/stop.py`) nor runs under `LiveControl.controlled`
(`unlit/modules/runstore/adapters/live_control.py`); a blocking call on the event loop thread, which stalls the watcher.

**Confirm by:** naming the longest stretch between two looks at the signal on that path, and showing it is unbounded or
longer than the control poll.

**Severity:** high when cancel cannot land at all; medium when it lands late.

**Not a finding:** a step the design makes atomic (a transaction, a commit) that the stop is applied after; the
watcher's own loop in `LiveControl.watch`.

**Example:** `examples.md`, section DC4 stop-not-honoured.

### DC5 half-state-on-interrupt

A timeout, signal, exception or crash leaves a worktree, branch, lease, claim, transaction or card state that the next
resume cannot read, or must repair by hand.

**Detection:** judgment

**Look for:** a multi-step change (event then row, claims then lease, branch then card) with no transaction, no
ordering that leaves a readable state after each step, or no cleanup in `finally` or `__exit__`; a background thread
that can die silently (the heartbeat of `Lease` in `unlit/modules/runstore/adapters/live_control.py`); a cleanup that can
raise and replace the original error.

**Confirm by:** naming the step after which an interruption leaves the bad state, and what the next `resume` or
`status` then reads. A test that kills or fails the code at that step settles it.

**Severity:** high.

**Not a finding:** a state the next run reads and repairs by design: a stale lease taken over
(`test_a_lease_takes_over_a_holder_that_is_stale_at_its_own_clock`), or an abandoned store whose events still replay.

**Example:** `examples.md`, section DC5 half-state-on-interrupt.

### DC6 cross-lane-coupling

A story lane reads or writes another lane's state (its worktree, branch, checkpoint, claims, card) outside the
merged-base path.

**Detection:** judgment

**Look for:** a function given a story or card id that reaches state keyed by another id; a path or branch name built
from a sibling's id; a shared mutable object passed to two lanes. No lane code exists yet: it comes with milestone 5,
so today this check mostly reads diffs.

**Confirm by:** showing that two lanes running at once can change each other's result.

**Severity:** high.

**Not a finding:** reading the merged base, which is the sanctioned channel between lanes; the claim check that refuses
a key another live run holds (`test_a_lease_refuses_a_key_another_live_run_claims`).

**Example:** `examples.md`, section DC6 cross-lane-coupling.

## What this axis leaves to others

Do not report these here; something else already holds them:

- placement, imports and allowed libraries: `uv run xarch check --strict`;
- a missing test for a row of an engine test map, and a map finding left open: the meta-tests of story S1;
- a test that asserts on wall-clock time: the S1 meta-test.

None of DC1 to DC6 is mechanical, so none names a guard.
