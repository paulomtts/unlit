# AUD.2.2 audit: the test-quality and parity axes

Card `baa3ac9e`, the second subtask of story S2 ("The audit axes", card `a029a95d`) of the audit milestone (card
`c2ae8a53`, "Audits: three axes, three meta-tests, and a run of them when a milestone finishes"). As in the sibling
card AUD.2.1 (`docs/superpowers/specs/aud-2-1-audit-the-5fa6d32a.md`), the milestone has no design document under
`docs/superpowers/specs/`; its design is the milestone card's description, cited as "milestone, ¶ n" (paragraphs
counted from the top of that description, read with `brd list` from the main checkout: ¶ 1 "Build `unlit`'s audit
suite", ¶ 2 "Rule: what `xarch` can enforce", ¶ 3 "Three axes", ¶ 4 "Three meta-tests", ¶ 5 "One workflow",
¶ 6 "Trigger when a milestone finishes", ¶ 7 "Out of scope"). The sibling's spec is cited as "AUD.2.1 spec §n".

This card writes four markdown files and nothing else:

- `.claude/skills/audit/dimensions/test-quality/CHECKLIST.md`
- `.claude/skills/audit/dimensions/test-quality/examples.md`
- `.claude/skills/audit/dimensions/parity/CHECKLIST.md`
- `.claude/skills/audit/dimensions/parity/examples.md`

It changes no code, no test, no map and no doc: nothing under `unlit/`, `tests/`, `docs/project/`, `docs/roadmap.html`,
`pyproject.toml`, `architecture/` or the profile.

"Nomica's model" is `/home/mtts/Code/nomica/.claude/skills/audit/dimensions/test-quality/CHECKLIST.md` (and its
`examples.md`). It is read, never edited. The shape copied is the one AUD.2.1 already wrote in this repository,
`.claude/skills/audit/dimensions/domain-correctness/{CHECKLIST.md,examples.md}`; where this spec says "as in
domain-correctness", copy that file's form.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| The suite is modelled on Nomica's, cut down to what `xarch` and the tests cannot do | milestone ¶ 1; card |
| What `xarch` can enforce, `xarch` enforces; no axis repeats a profile check | milestone ¶ 2; card |
| Each axis is `.claude/skills/audit/dimensions/<axis>/CHECKLIST.md` with Nomica's frontmatter (id, name, detection, scopes, applies-to, guard) | milestone ¶ 3 |
| test-quality: each test has a failure story; no wall-clock budgets; no duplicated or wrong-tier coverage; fakes behave like what they replace | milestone ¶ 3, item 2; card |
| parity: each `left` row has a reason and a milestone; a behaviour with neither a recording nor a test is a finding; docs and the roadmap say what the code does | milestone ¶ 3, item 3; card |
| The three meta-tests live in `tests/architecture/` and run with `uv run pytest -q`: every map row names a test that exists (AUD.1.1, `42bb1425`); every `Findings` entry names the milestone or card that closes it (AUD.1.2, `2fde2a40`); no wall-clock assertion in `tests/` (AUD.1.3, `e3a5abae`) | milestone ¶ 4; cards of story S1 |
| A fixed finding becomes a new scenario or test, so it stays closed | milestone ¶ 6, item 2 |
| Nomica's access-tenancy, runtime-coherence and usability axes are out of scope | milestone ¶ 7 |
| Same shape as AUD.2.1: frontmatter, opening, one section per check, closing "What this axis leaves to others", and an `examples.md` | card; AUD.2.1 spec §3, §4 |
| State plainly in each checklist what is already guarded and what is left to the agent | card |
| Deviations from `am` are listed in `docs/project/engine-deviations.md`; an obvious, fixable issue is fixed even when it deviates | card |
| A fake is checked for shape only; "a fake that drifts in behavior is caught in review, and that risk is accepted" | `docs/project/testing.md` §8.4 |
| Only a test of the port tier imports `tests/fakes/`; an adapter's unit test "may not import" fakes | `docs/project/testing.md` §9 (`tiers`); `uv run xarch where tests/modules/runstore/adapters/test_x.py` |
| `xarch`'s `no-duplicates` does not compare tests | `docs/project/testing.md` §9 |
| A `left` row's note gives the reason and, if it has one, the milestone that brings it | `docs/project/engine-test-map/README.md` l. 15-16 |
| Prose is plain and short; each check states a failure class, its id, how it is detected, and a real example from this repository where one exists | card |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` stay green | card |
| Never edit `tests/scenario/`, the profile, a guard, `/home/mtts/Code/agent-manager-pin`, Nomica, or `~/.local` | card |

## 2. Two facts the card assumes that are not yet true

1. **The three guards do not exist on this branch.** `tests/architecture/` holds only `test_rules.py`. AUD.1.1's test
   is on its own branch (`aud/task-aud-1-1-tests-every-42bb1425`, file
   `tests/architecture/test_map_rows_name_real_tests.py`), not merged; AUD.1.2 and AUD.1.3 have no commit yet. So a
   `guard:` value names the card, not a file (section 3.1), and the body of each guarded check says "lands with card
   AUD.1.n" in one line. A reader must not report "the guard is missing" as a finding of this axis.
2. **No fake and adapter share a contract test today, and the profile allows none.** A shared contract test would
   import a fake and an adapter in one file. An adapter's test (unit tier, `tests/modules/<m>/adapters/`) "may not
   import" fakes; a test of the port tier (integration, `tests/modules/<m>/application/`) may import fakes but not
   `adapters/`. Writing one needs a profile change, which is the maintainer's to approve (AGENTS.md, "When the rules
   themselves must change"). This card does not change the profile and does not write such a test. TQ4 therefore
   states the standard, says plainly that it is unmet and why, and reports in two classes (section 4.3, TQ4). The
   result note of this card repeats the blocker for the maintainer.

## 3. Common shape (both checklists)

### 3.1 Frontmatter

YAML between `---` lines, keys in this order: `name`, `description`, `principle`, `standards`, `checks`. Each check is
a one-line flow mapping with keys in this order: `id`, `name`, `detection`, `scopes`, `applies-to`, and `guard` only on
a check that has one. No `was`, `sweep` or `procedure` key (AUD.2.1 spec §3.1). The frontmatter must parse with
`yaml.safe_load` into a mapping with exactly those five keys.

A `guard` value is a single-quoted string of the form `'card AUD.1.n (<8-hex id>): <what it checks>, tests/architecture/'`.
It names the card because the file does not exist yet (section 2, fact 1).

`applies-to` is one single-quoted string; several globs are joined by `, ` as in Nomica's TQ5. Every check of an axis
carries the axis's whole `applies-to` from the card.

### 3.2 Body, opening

As in domain-correctness: `# <axis>`, `**Principle:**` and the principle sentence, a "Why it matters" paragraph naming
how this axis differs from `xarch`, domain-correctness and the other axis of this card, and a "How to read a finding
here" paragraph: a suspected finding is confirmed by a stated procedure (a test read or run, a trace, a file compared
with another), never by impression; a suspicion a test or a map row already disproves is rejected and the proof is
cited; a fixed finding becomes a test or a corrected map or doc line (milestone ¶ 6, item 2).

### 3.3 One section per check

Each check is a `### <ID> <name>` section, in id order, with these parts in this order (domain-correctness's seven,
plus **Guarded** after Detection, because the card asks each checklist to say what is guarded):

1. one or two sentences stating the failure;
2. `**Detection:** judgment`;
3. `**Guarded:**` either "no guard" or what the guard holds, then "Left to you:" and what the guard cannot see; when
   the guard has not landed, one sentence saying so;
4. `**Look for:**` with this repository's names;
5. `**Confirm by:**`;
6. `**Severity:**`;
7. `**Not a finding:**`;
8. `**Example:**` a pointer to the matching section of `examples.md`.

### 3.4 Closing section

`## What this axis leaves to others`: a list of what not to report here and what holds it, then one sentence naming the
checks that have a guard and the ones that have none.

### 3.5 Names

Every file, class, function, test, map finding and commit named in the four files must exist in the tree (or in `git
log`) at the time of writing, except the guards of section 2, fact 1, which are named by card. A name that cannot be
found is dropped, not guessed. Finding numbers are quoted from the map files.

## 4. test-quality

### 4.1 Frontmatter

- `name: test-quality`
- `description:` one sentence: a test in `tests/` that cannot fail for a reason — no production change would break it,
  it leans on the wall clock, it repeats another test's proof or proves its subject at the wrong tier, or it runs on a
  fake that behaves unlike the adapter it stands in for.
- `principle:` every test names the production change that would make it fail, proves it once at the cheapest tier
  that can, never waits on or measures time, and runs on stand-ins that answer as the real thing does.
- `standards: [docs/project/testing.md, docs/project/architecture.md, docs/project/engine-test-map/README.md]`
- `checks:` exactly:

```yaml
checks:
  - {id: TQ1, name: no-failure-story, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
  - {id: TQ2, name: wall-clock-budget, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**', guard: 'card AUD.1.3 (e3a5abae): no wall-clock assertion in tests/, tests/architecture/'}
  - {id: TQ3, name: duplicate-or-wrong-tier, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
  - {id: TQ4, name: fake-unlike-adapter, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
```

### 4.2 Opening

"Why it matters": the engine is ported with its tests first and changed afterwards (roadmap risk "Porting and
redesigning at once hides which of the two broke a test"); a test that cannot fail, or fails on a slow machine, gives
that porting no protection. It names the others: `xarch` holds where a test lives and what it imports; domain-correctness
asks whether the engine's state stays true; parity asks whether `unlit` does what `am` did. The opening also says that
`tests/scenario/` is frozen (never edited), so a finding there is reported, not fixed.

### 4.3 Checks

**TQ1 no-failure-story.** A test whose assertions no plausible change to production code would break. Guarded: no
guard; `scenario-coverage` holds only that each `Result` variant has a row. Look for: an assertion that holds whatever
the code does (a value the test set itself in `given`, `is not None` on a value that is never `None`, a length with no
content); an assertion on what a fake holds when the `Result` already says it (`testing.md` §6 litmus); a call-count
or call-argument assertion on a mock as the only proof; a spy on a private attribute (`am`'s spy on `Store._conn.close`
is the model of what not to copy). Confirm by: name, in one sentence, the production change that should fail the test;
then make that change in the working tree, run the test, and restore the file (`git diff` empty after); a test that
still passes is the finding. Severity: high when it is the only test a map row names for an `am` behaviour; medium
otherwise. Not a finding: a test whose failure story is a refusal (it fails if the code stops raising); a table row
whose story is the row's `then`. Example: `examples.md` TQ1.

**TQ2 wall-clock-budget.** A test that asserts on elapsed time, or whose result depends on how fast the machine is.
Guarded: card AUD.1.3's meta-test reports an `assert` on a `time.monotonic()`, `time.time()`, `time.perf_counter()`
or `datetime.now()` difference, or on an `elapsed`, `duration` or `*_seconds` value against a literal, and allows a
polling deadline only through one named helper; it lands with card AUD.1.3. Left to you: a `time.sleep` used to "let a
thread run" before an assertion; a deadline loop written inline instead of through the helper; a timeout so short the
test fails under load; a test that reads the real clock where `FakeClock` (`tests/fakes/fake_clock.py`) or an
injected clock and sleep would do. Confirm by: name the step that waits on real time and show the assertion after it
depends on that wait being long or short enough. Severity: medium (flaky, not wrong). Not a finding: a wait for a
thread or process to reach a state, through the named helper (today `_wait_enqueued` in
`tests/modules/runstore/adapters/test_db_run_store.py`), with no assertion on how long it took; the soak tier
(`tests/soak/`, outside `uv run pytest -q` by `norecursedirs`) holding a run long, as long as it asserts outcomes, not
durations. Example: `examples.md` TQ2.

**TQ3 duplicate-or-wrong-tier.** Two tests that prove the same behaviour, or a test that proves its subject at a tier
whose litmus it fails. Guarded: `xarch`'s `tiers` and `test tree` guards hold where a test lives and what it imports;
`no-duplicates` does not compare tests. Left to you: whether what the test proves matches its tier's "tier proves" and
"tier litmus" lines (`uv run xarch where <test path>`); an acceptance or integration test re-proving a rule a unit test
already proves; the same assertion in two files of one tier; a table row and a standalone test with the same `given`
and `then`. Confirm by: name both tests and the one behaviour they share, or quote the litmus line the test fails.
Severity: low for a duplicate, medium for a wrong tier. Not a finding: a duplication the tier's import rule forces and
the map records (`test_contention.md` Finding 4); an acceptance test that proves the wiring of a behaviour a unit test
proves in full (`test_db.md` Finding 5). Example: `examples.md` TQ3.

**TQ4 fake-unlike-adapter.** A fake in `tests/fakes/` that answers differently from the real adapter of its port, so
an integration test passes on a path production cannot take, or fails to reach one it can. The standard is that a fake
and its real adapter share a contract test. Guarded: `stand-ins` holds that each read port has a `Fake<Port>`; the type
checker holds its shape (`testing.md` §8.4). Left to you: behaviour. The checklist says plainly: no fake and adapter
share a contract test today, and the profile allows none to be written (section 2, fact 2), so until the maintainer
decides, report two classes:
- a **divergence**: on an input an integration test feeds it, the fake returns, raises or refuses differently from the
  adapter or from the port's docstring (a fake that accepts a row the adapter's foreign key refuses, a fake that never
  returns the "stop" answer the port documents); severity high; fix the fake, and add the adapter-side test if the
  adapter's behaviour was unproved;
- a **missing contract**: a fake and its adapter exist with no shared contract test; severity low; one finding per
  module, listing the pairs, addressed to the maintainer, never "fixed" by a test that breaks a tier rule.
Look for: the port's docstring (`application/ports/`), the fake (`tests/fakes/fake_<port>.py`) and the adapter
(`adapters/`), side by side, on error paths and edge values first. Confirm by: name the input, the fake's answer and the
adapter's answer, the latter from the adapter's test or by running it. Not a finding: a fake that is simpler on a path
no integration test reaches; a fake that records calls for assertions where the adapter writes rows, as long as its
answers agree. Example: `examples.md` TQ4.

### 4.4 What this axis leaves to others

Placement, imports, which tiers may import fakes, the stand-ins rule, `#` comments, skipped or expected-to-fail tests
and the pure parts' `uses.never` list (`uv run xarch check --strict`); a `Result` variant with no table row
(`scenario-coverage`); a map row naming a test that does not exist (card AUD.1.1's meta-test); an `assert` on elapsed
time (card AUD.1.3's meta-test). One closing sentence: TQ2 has a guard; TQ1, TQ3 and TQ4 have none.

## 5. parity

### 5.1 Frontmatter

- `name: parity`
- `description:` one sentence: `unlit` and `am` part ways without the record saying so — an `am` behaviour no
  recording or `unlit` test proves and no map row accounts for, a deviation from `am` not listed with the recording it
  differs from, or a doc or the roadmap saying something the code does not do.
- `principle:` every `am` behaviour is proved in `unlit`, left with a reason and the milestone that brings it, or
  listed as a deviation, and every doc says what the code does today.
- `standards: [docs/project/engine-test-map/README.md, docs/project/engine-deviations.md, tests/scenario/TEST_MAP.md, tests/scenario/NOT_RECORDED.md]`
- `checks:` exactly (one line each; the `applies-to` string is the card's list):

```yaml
checks:
  - {id: PA1, name: unaccounted-behaviour, detection: judgment, scopes: [diff, unit], applies-to: 'docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md', guard: 'card AUD.1.1 (42bb1425): every test-map row names a test that exists, tests/architecture/'}
  - {id: PA2, name: unlisted-deviation, detection: judgment, scopes: [diff, unit], applies-to: 'docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md'}
  - {id: PA3, name: docs-unlike-code, detection: judgment, scopes: [diff, unit], applies-to: 'docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md', guard: 'card AUD.1.2 (2fde2a40): every Findings entry names what closes it, tests/architecture/'}
```

The card's four statements become three ids: PA1 holds both "each `left` row has a reason and the milestone" and "a
behaviour with neither a recording nor a test is a finding" (they are one question: is each `am` behaviour accounted
for?), and its guard is the row-to-test half; PA2 is the deviations list; PA3 is docs and roadmap, whose guard is the
closing half.

### 5.2 Opening

"Why it matters": the port's promise is `am`'s behaviour, unchanged unless the maintainer chose a fix; the maps and the
deviations list are how the maintainer lands each milestone (`engine-test-map/README.md` l. 1-4), so a silent gap or a
stale line misleads the person deciding. It names the others: `xarch` holds code placement; test-quality asks whether a
named test can fail; domain-correctness asks whether the engine's state stays true. It says that recordings live in
`tests/scenario/recordings/` and are never edited, so a finding against one is fixed in the map, the deviations list
or the code, never in the recording.

### 5.3 Checks

**PA1 unaccounted-behaviour.** An `am` behaviour of the code a milestone brought over that no `unlit` test and no
recording proves, and that no `left` row accounts for with a reason and the milestone that brings it. Guarded: card
AUD.1.1's meta-test reports a row whose verdict is not `left` and whose `unlit test` cell names a test that does not
exist; it lands with card AUD.1.1. Left to you: (a) a `left` row whose note has no reason, or no milestone and no
"never" reason (not brought over, by design, held by `xarch check --strict`); (b) a `left` row whose milestone is
already done per `docs/roadmap.html`; (c) a `moved`, `reshaped` or `carried` row whose named test exists but proves
something else (the guard checks existence only); (d) an `am` test file of brought-over code with no map file, or an
`am` behaviour neither a recording (`tests/scenario/TEST_MAP.md`) nor a map row names. Confirm by: quote the row, or
name the `am` test and show that no map, recording or `unlit` test covers it. Severity: medium for (a) and (b), high for
(c) and (d). Not a finding: a whole file left with its reason and milestone given once, in the map's `Findings` or the
README (`test_task.md`, `test_declared.md`, `test_integrate.md`: milestone 4, README l. 52-53); a "never" reason with
no milestone (`test_cli.md` Finding 6, `MigrationRequiredError` rows, "None, by design"); a note "as above" or "the
same" under a row that has both. Example: `examples.md` PA1.

**PA2 unlisted-deviation.** `unlit` prints or does something other than `am` on purpose, and
`docs/project/engine-deviations.md` has no section for it, or the section does not name what it differs from. Guarded:
no guard. Look for: a map finding that says `am` did otherwise and was changed ("`am` never did", "differs from the
recording", "Flagged for the maintainer" on a behaviour change); a section missing one of `**am.**`, `**unlit.**`,
`**Differs from.**`, `**Commit.**`, `**Milestone 5.**`; a "Differs from" that names no recording and no `am` test and
does not say none pins it. Confirm by: name the `am` behaviour (an `am` test, a recording in
`tests/scenario/recordings/`, or `am` source at commit `74cc2a0`) and the `unlit` code or test that differs. Severity:
high when the difference shows in an output a recording holds (milestone 5's replay will fail on it), medium otherwise.
Not a finding: a difference in internal shape no output shows and the map marks "None, by design" (`test_db.md`
Finding 2, `open_db` has no `root`); a deviation listed with "No `am` test and no recording pins it" (section "A naive
`now` given to `backup_path` is UTC"). Example: `examples.md` PA2.

**PA3 docs-unlike-code.** A line of `docs/project/*.md`, a map or `docs/roadmap.html` states what the code does, and
the code does something else. Guarded: card AUD.1.2's meta-test reports a map `Findings` entry with no closing
statement (`Closed by …`, `Milestone N`, `None, by design`, the maintainer's call); it lands with card AUD.1.2. Left to
you: whether the closing is still true (a "No production code uses `DbOutbox` yet" after a caller lands; a `Milestone
5` finding whose milestone is done; the README's count table after a map changes) and whether prose and the roadmap
(`stopped`, `stand`, `phases`, `decisions` in the `roadmap-data` JSON) match `main`. Confirm by: quote the line and show
the code, test or `git log` entry that contradicts it. Severity: medium; high when the line is one the maintainer acts
on to land a milestone (a map's `Findings`, the roadmap's `stopped`). Not a finding: a line about a milestone not yet
started that describes the plan, worded as plan. Example: `examples.md` PA3.

### 5.4 What this axis leaves to others

Code placement and imports (`uv run xarch check --strict`); a map row naming a test that does not exist (AUD.1.1); a
`Findings` entry with no closing statement (AUD.1.2); whether a named test can fail (test-quality TQ1); recording
replay itself (the scenario tier, `tests/scenario/`, frozen). One closing sentence: PA1 and PA3 have a guard for one
half each; PA2 has none.

## 6. `examples.md` (both axes)

`# <axis> — examples`, then one `## <ID> <name>` section per check, in id order. Each real example gives what went
wrong (or, marked "positive", what was right and what to copy), the file, the fix, and the test or map line that now
proves it. A candidate the map flags for the maintainer is marked "open, the maintainer's call" and is not called a
confirmed finding. A section with no real example says "None recorded." and gives a sketch labelled "Sketch, not a
recorded finding", with real names. Every row below was checked against the tree when this spec was written; the writer
re-checks each name (section 3.5).

### 6.1 test-quality

| Check | Example | Where | Fix / status | Proof |
|---|---|---|---|---|
| TQ1 | positive: `am` spied `Store._conn.close`; `unlit` proves the connection is closed by behaviour | `test_store.md` Finding 2 | the thread is joined, then the connection reports closed | `test_close_stops_the_writer_and_closes_both_connections` (`tests/modules/runstore/adapters/test_db_run_store.py`) |
| TQ1 | positive: `am`'s eighteen delegation tests were spies; the row stays `left`, proved by behaviour | `test_leases.md` Finding 4 | behaviour tests through the store | `test_db_run_store.py::test_a_first_take_lease_writes_one_lease_acquired_event` |
| TQ1 | positive: the fence proved through `record_*`, not through a spy | `test_store.md` Finding 1 | — | `test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row` |
| TQ2 | positive: the WAL retry's clock and sleep are injected, so the tests count pauses instead of timing them | `test_db.md` Findings 3 and 8 | — | `RunsDatabase` (`unlit/modules/runstore/adapters/runs_database.py`), `BusyRetry` (`unlit/modules/runstore/adapters/busy_retry.py`) |
| TQ2 | positive: the soak tests run outside the suite, by hand | `test_contention.md` Finding 2 | `norecursedirs` in `pyproject.toml` | `uv run pytest tests/soak -q` |
| TQ2 | positive: a wait for the writer thread goes through one helper | `tests/modules/runstore/adapters/test_db_run_store.py` | `_wait_enqueued` | card AUD.1.3 makes it the only allowed form |
| TQ3 | duplication forced by the tier: the soak test writes with its own `_write_story` and checks `sqlite_errorcode == SQLITE_BUSY`, because it may import only `adapters/` and `bootstrap/`; `immediate` and `is_busy` are proved in `test_runs_database.py` and `test_busy_retry.py` | `test_contention.md` Finding 4 | open, the maintainer's call; recorded, so not a finding | the map entry |
| TQ3 | positive: the acceptance test proves only the wiring (`runs.db` opened beside `unlit.db`) | `test_db.md` Finding 5 | — | `tests/acceptance/test_status.py::test_status` row `newer-runs-db` |
| TQ4 | missing contract (today's state): `FakePolls` (`tests/fakes/fake_polls.py`) and `SleepingPolls` (`unlit/modules/runstore/adapters/sleeping_polls.py`) share the port `Polls` (`unlit/modules/runstore/application/ports/polls.py`) and no contract test; both answer `True` then `False` without pausing once spent, which is what a contract test would pin | as named | open, the maintainer's call (section 2, fact 2) | `test_sleeping_polls` (`tests/modules/runstore/adapters/test_sleeping_polls.py`) proves the adapter side only |
| TQ4 | missing contract: `FakeCardRepo` (`tests/fakes/fake_card_repo.py`) and `DbCardRepo` (`unlit/modules/board/adapters/db_card_repo.py`) | as named | open, the maintainer's call | `tests/modules/board/adapters/test_db_card_repo.py`, adapter side only |
| TQ4 | the risk a divergence carries: the store's `SqliteClient` refuses a row naming no `projects` row where `am` stored it; a fake or hand-built row that skipped the foreign key would pass where the adapter refuses | `test_outbox.md` Finding 3, `test_leases.md` Finding 3 | no fake of these adapters exists yet (no port; `test_outbox.md` Finding 1, `test_leases.md` Finding 1); the first port's fake must refuse the same | `test_enqueue_comment_refuses_a_project_with_no_row`, `test_take_lease_refuses_a_project_with_no_row`, `test_add_control_refuses_a_project_with_no_row` |

### 6.2 parity

| Check | Example | Where | Fix / status | Proof |
|---|---|---|---|---|
| PA1 | positive: each `left` row of `run` and `resume` names its command and milestone | `test_cli.md` rows at l. 176-208 (`` `run`: milestone 5 ``, `` `resume`: milestone 5 ``) | — | the rows |
| PA1 | weak note: `test_not_resumable_is_a_cli_error_and_rides_the_handled_tuple:461` is `left` with "milestone 5" and no reason, between `resume` rows | `test_cli.md` l. 192 | low; the reason is implied by its neighbours; correct the note to `` `resume`: milestone 5 `` when the map is next edited | the row |
| PA1 | positive: a "never" reason with no milestone | `test_cli.md` Finding 6 (`MigrationRequiredError` rows, "None, by design") | — | the finding |
| PA1 | positive: whole files left once, for milestone 4 | `test_task.md`, `test_declared.md`, `test_integrate.md`; README l. 52-53 | — | the README |
| PA2 | positive: a deviation listed with the recording it differs from | `test_contention.md` Finding 3; section "The writer's busy timeout is 250 ms" of `engine-deviations.md` (`store_busy_exit_3`, commit `78fa7bf`) | — | `test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting` |
| PA2 | candidate: the foreign key on `board_comments.project_id`, `run_leases`, `run_claims`, `run_controls` refuses what `am` stored, and has no section in `engine-deviations.md` | `test_outbox.md` Finding 3, `test_leases.md` Finding 3 | open, the maintainer's call ("Flagged for the maintainer"); if kept, it gets a section | the three `..._refuses_a_project_with_no_row` tests |
| PA2 | candidate: `backup`'s refusal text starts `unlit backup refused` and its help names `unlit-<UTC stamp>.db`, while `contract_backup.json` keeps `am`'s text; no section in `engine-deviations.md` | `test_backup.md` Finding 1 | open, the maintainer's call ("story S6's outside proof maps it") | the finding |
| PA3 | candidate: the roadmap's decision Q3 answers "Does unlit run audits?" with "No … by hand", while this milestone adds an audit suite and a rule that runs it when a run finishes | `docs/roadmap.html`, `roadmap-data` `decisions`, id `Q3` | open; reported in this card's result note, not edited here | milestone ¶ 6 |
| PA3 | positive: a finding whose closing is still true | `test_outbox.md` Finding 1 ("No production code uses `DbOutbox` yet"): `grep -rn DbOutbox unlit` finds it only in `adapters/` | — | the grep |

## 7. Error paths

- `.claude/` ignored by git: `git check-ignore -v .claude/skills/audit/dimensions/parity/CHECKLIST.md` printed nothing
  when this spec was written (exit 1), so plain `git add` works. If it prints a rule, use `git add -f` and say so in the
  commit message.
- A cited name missing from the tree: drop or correct it; never cite a test that does not exist.
- AUD.1.x lands before this card is executed: still name the guard by card (section 3.1), so the four files do not
  depend on the merge order; the S3 workflow card resolves a card to its file.
- A gate turns red: the change is markdown outside `unlit/` and `tests/`, so a red gate means something else changed;
  stop and report it rather than editing code or tests.
- A finding found while writing (for example the PA3 roadmap Q3 line): report it in the result note; do not fix it here.

## 8. Proof

No new automated test, for the reason AUD.2.1 spec §6 gives: the files are agent instructions, the S1 meta-tests cover
maps, not checklists, and a test pinning prose has no failure story (TQ1). The proof is a list of checks run by hand
and the three gates.

| # | Check | How | Why this and not a test |
|---|---|---|---|
| P1 | test-quality frontmatter parses, has exactly `name`, `description`, `principle`, `standards`, `checks`, and the four checks of section 4.1 with their ids, names, `detection: judgment`, `scopes: [diff, unit]`, `applies-to: 'tests/**'`, and `guard` on TQ2 only | `uv run python -c` with `yaml.safe_load` on the text between the first two `---` lines, asserting each value | one-off shape check; a standing test of skill files is not in this milestone |
| P2 | parity frontmatter, as P1 for section 5.1: three checks PA1 to PA3, the card's `applies-to` string on each, `guard` on PA1 and PA3 only | as P1 | as P1 |
| P3 | each `standards` path exists | `ls` each | one-off |
| P4 | every backticked test name in the four files exists | `grep -rn "def <name>\b" tests` for each (strip a `[row]` suffix and a `file::` prefix) | guards against invented names |
| P5 | every backticked `unlit/...`, `tests/...` and `docs/...` path exists, and every class named exists | `ls`; `grep -rn "class <Name>" unlit tests` | one-off |
| P6 | every map finding cited says what the example says | open the map at the finding number | one-off |
| P7 | each body has one `### <ID> <name>` section per check, in order, each with the eight parts of section 3.3 in order, and the closing section of 3.4 | `grep -n "^### \|^\*\*[A-Z][a-z ]*:\*\*" CHECKLIST.md` and read | one-off |
| P8 | each `examples.md` has one `## <ID> <name>` section per check, in order; sketches and candidates are labelled | `grep -n "^## " examples.md` and read | one-off |
| P9 | the TQ4 section says plainly that no shared contract test exists and the profile allows none; each guarded check says its guard lands with its card | read | the card's "state plainly" requirement |
| G1 | `uv run pytest -q` green | gate | unchanged suite |
| G2 | `uv run ruff check` green | gate | as G1 |
| G3 | `uv run xarch check --strict` green | gate | as G1 |

## 9. Out of scope

- The domain-correctness checklist (card AUD.2.1, done).
- The three meta-tests in `tests/architecture/` (story S1: AUD.1.1, AUD.1.2, AUD.1.3), and replacing a `guard:` card
  label with the file path once a meta-test lands.
- The audit workflow `.claude/workflows/audit.js`, the audit `SKILL.md`, and the trigger rule in `CLAUDE.md` and memory
  (story S3, card `9fc7ec85`).
- A shared contract test for any fake and adapter, and the profile change it needs (section 2, fact 2): the maintainer's
  call.
- Fixing any finding these checklists would raise today: the PA1 note at `test_cli.md` l. 192, the PA2 candidates
  (foreign keys, backup text), the PA3 roadmap Q3 line, the TQ4 missing contracts. They are listed as examples and in
  the result note, not fixed.
- Nomica's TQ5 tier-isolation (pytest invocation discipline; `xarch` and `pyproject.toml` hold it here) and TQ6
  untested-behaviour (a diff of `unlit/` with no test; the meta-tests and the maps hold the `am` half, and
  domain-correctness reads the engine's diffs).
- Any edit to Nomica, `tests/scenario/`, a map, a doc, the roadmap, the profile, a guard,
  `/home/mtts/Code/agent-manager-pin`, or `~/.local`.

## 10. For the planner

Two tasks, one per axis: each writes its `CHECKLIST.md` and `examples.md`, runs its P checks (P1, P3-P9 for
test-quality; P2-P8 for parity) and the gates, and commits its two files. A reviewer can reject one axis and approve the
other; within an axis the checklist points into its examples, so they stay together. Each commit adds only its two files
(with `-f` only if section 7 says so) and ends with the attribution lines the session gives.

---

# AUD.2.2 test-quality and parity checklists Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Write the test-quality and parity audit axes: `CHECKLIST.md` and `examples.md` under `.claude/skills/audit/dimensions/test-quality/` and `.claude/skills/audit/dimensions/parity/`, with every name in them checked against the tree.

**Architecture:** Four markdown files of agent instructions in the shape AUD.2.1 already wrote for domain-correctness (frontmatter, opening, one section per check, closing "What this axis leaves to others", and an `examples.md`), plus a **Guarded:** part per check. No code, no test: for prose, the RED step is a shape-and-name check script (the spec's P checks) run first against the missing files so it fails, then run again once the files exist so it passes. One task per axis, so a reviewer can reject one axis and approve the other.

**Tech Stack:** Markdown with YAML frontmatter; `uv run python` (PyYAML) for the shape check; `grep` and `ls` for name checks; gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/aud-2-2-audit-the-test-baa3ac9e.md` (prepended above).

## Global Constraints

- Only four files are added: `.claude/skills/audit/dimensions/test-quality/CHECKLIST.md`, `.claude/skills/audit/dimensions/test-quality/examples.md`, `.claude/skills/audit/dimensions/parity/CHECKLIST.md`, `.claude/skills/audit/dimensions/parity/examples.md`. Nothing under `unlit/`, `tests/`, `docs/project/`, `docs/roadmap.html`, `pyproject.toml`, `architecture/` or the profile changes.
- Never edit `tests/scenario/`, the profile, a guard, `/home/mtts/Code/agent-manager-pin`, Nomica (`/home/mtts/Code/nomica`), or `~/.local`.
- Frontmatter keys, in order, exactly: `name`, `description`, `principle`, `standards`, `checks`. No `was`, `sweep` or `procedure` key.
- Each check is a one-line flow mapping with keys in this order: `id`, `name`, `detection`, `scopes`, `applies-to`, and `guard` only on a check that has one. Every check has `detection: judgment` and `scopes: [diff, unit]`.
- A `guard` value is a single-quoted string `'card AUD.1.n (<8-hex id>): <what it checks>, tests/architecture/'`. It names the card, because the meta-test file does not exist on this branch; the body says the guard "lands with card AUD.1.n", and that its absence is not a finding.
- test-quality `applies-to` is `'tests/**'`. parity `applies-to` is `'docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md'`.
- Each check section has these parts in this order: the failure (one or two sentences), `**Detection:** judgment`, `**Guarded:**` (with "Left to you:"), `**Look for:**`, `**Confirm by:**`, `**Severity:**`, `**Not a finding:**`, `**Example:**`.
- Every file, class, function, test, map finding and commit named must exist in the tree or in `git log`; a name that cannot be found is dropped, not guessed. Finding numbers are quoted from the map files. An `am` test name is always written with its `:line` suffix, as the maps write it, so it is never mistaken for an `unlit` test.
- A candidate the map flags for the maintainer is marked "Status: open" and is not called a confirmed finding. Nothing it points at is fixed by this card.
- `git check-ignore -v` on both `CHECKLIST.md` paths printed nothing (exit 1) while planning, so plain `git add` works; use `git add -f` only if it prints a rule, and say so in the commit message.
- If a gate turns red, stop and report it; do not edit code or tests.
- Prose is plain and short.
- The executor's final report (the card's result note) repeats, for the maintainer: TQ4's blocker (no fake and adapter can share a contract test without a profile change, spec section 2, fact 2) and the open items these checklists would raise today, none of them fixed here: the `test_cli.md` line 192 note, the foreign keys `am` never had, `backup`'s text, and the roadmap's decision Q3.

## Review Focus

1. An `unlit` test or helper named in a file that does not exist, or an `am` test name (from a map) mistaken for an `unlit` one, so an auditor chases a proof that is not there. Pinned by P4 in each task's check script: every backticked `test_*` name with no `:line` suffix must have a `def` in `tests/`, and the helpers `_wait_enqueued` and `_write_story` are checked by name.
2. Frontmatter that does not parse, or parses into other values: a `guard` string holds `: `, so unquoted it breaks `yaml.safe_load`, and a flow mapping with keys out of order still compares equal as a dict. Pinned by P1 and P2: the script compares each check's values and its key order.
3. A finding number that does not say what the example says (for example `test_db.md` Finding 5 is the `newer-runs-db` wiring, Finding 2 is `open_db` with no `root`). Pinned by the "Re-read each quoted finding" step of each task, which prints each finding's first line next to what the example claims.
4. An auditor reporting "the guard is missing" because the AUD.1.x meta-test has not landed, or a `guard` naming a file path that does not exist. Pinned by P9: each guarded check's section must contain "lands with card AUD.1.n" and "not a finding", and P5 fails on any backticked `tests/architecture/...` path that does not exist.
5. A candidate (`Flagged for the maintainer`) written as a confirmed finding, or "fixed" in a map or doc by the writer. Pinned by P8 (each paragraph opening with "Candidate", "Missing contract", "Weak note" or "Duplication forced" carries "Status: open") and by the commit step's `git status --short`, which must list only the task's two files.

---

### Task 1: The test-quality axis

**Files:**
- Create: `.claude/skills/audit/dimensions/test-quality/CHECKLIST.md`
- Create: `.claude/skills/audit/dimensions/test-quality/examples.md`
- Scratch (not committed): `/tmp/aud-2-2-tq-check.py`

**Interfaces:**
- Consumes: nothing from Task 2. Names cited (all verified while planning): `FakePolls` (`tests/fakes/fake_polls.py`), `SleepingPolls` (`unlit/modules/runstore/adapters/sleeping_polls.py`), `Polls` (`unlit/modules/runstore/application/ports/polls.py`, docstring: "`True`; `False`, without pausing, once the stream must stop polling"); `FakeCardRepo` (`tests/fakes/fake_card_repo.py`), `DbCardRepo` (`unlit/modules/board/adapters/db_card_repo.py`), `CardRepo` (`unlit/modules/board/application/ports/card_repo.py`); `FakeClock` (`tests/fakes/fake_clock.py`); `RunsDatabase` (`unlit/modules/runstore/adapters/runs_database.py`); `BusyRetry` (`unlit/modules/runstore/adapters/busy_retry.py`); `SqliteClient` (`unlit/infra/sql/client.py`); `DbOutbox`, `DbLeases`; `_wait_enqueued` (`tests/modules/runstore/adapters/test_db_run_store.py:266`); `_write_story` (`tests/soak/runstore/test_contention.py:146`); tests `test_close_stops_the_writer_and_closes_both_connections`, `test_a_first_take_lease_writes_one_lease_acquired_event`, `test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row` (all `tests/modules/runstore/adapters/test_db_run_store.py`), `test_status` (`tests/acceptance/test_status.py`, row `newer-runs-db`), `test_sleeping_polls` (`tests/modules/runstore/adapters/test_sleeping_polls.py`), `test_enqueue_comment_refuses_a_project_with_no_row` (`test_db_outbox.py`), `test_take_lease_refuses_a_project_with_no_row` and `test_add_control_refuses_a_project_with_no_row` (`test_db_leases.py`); map findings `test_store.md` 1 and 2, `test_leases.md` 1, 3 and 4, `test_db.md` 3, 5 and 8, `test_contention.md` 2 and 4, `test_outbox.md` 1 and 3.
- Produces: the two files, read by the audit workflow of story S3 (card `9fc7ec85`). The parity checklist (Task 2) names this axis's TQ1 in its closing section.

- [ ] **Step 1: Write the check script (the failing test)**

Create `/tmp/aud-2-2-tq-check.py` (outside the repo; it is not committed):

```python
"""P1, P3-P9 for card baa3ac9e, the test-quality axis. Run from the repository root."""

import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(".claude/skills/audit/dimensions/test-quality")
APPLIES = "tests/**"
NAMES = ["no-failure-story", "wall-clock-budget", "duplicate-or-wrong-tier", "fake-unlike-adapter"]
GUARDS = {"TQ2": "card AUD.1.3 (e3a5abae): no wall-clock assertion in tests/, tests/architecture/"}
LANDS = {"TQ2": "lands with card AUD.1.3"}
STANDARDS = ["docs/project/testing.md", "docs/project/architecture.md", "docs/project/engine-test-map/README.md"]
CLASSES = [
    "FakePolls", "SleepingPolls", "Polls", "FakeCardRepo", "DbCardRepo", "CardRepo", "FakeClock",
    "RunsDatabase", "BusyRetry", "SqliteClient", "DbOutbox", "DbLeases", "DbRunStore",
]
HELPERS = ["_wait_enqueued", "_write_story"]
PARTS = [
    "**Detection:** judgment", "**Guarded:**", "**Look for:**", "**Confirm by:**",
    "**Severity:**", "**Not a finding:**", "**Example:**",
]
LABELS = ("Candidate", "Missing contract", "Weak note", "Duplication forced")
CLOSING = "## What this axis leaves to others"
errors: list[str] = []

checklist = (ROOT / "CHECKLIST.md").read_text()
examples = (ROOT / "examples.md").read_text()

# P1: frontmatter
if not checklist.startswith("---\n"):
    errors.append("P1 no frontmatter")
_, front, body = checklist.split("---\n", 2)
meta = yaml.safe_load(front)
if list(meta) != ["name", "description", "principle", "standards", "checks"]:
    errors.append(f"P1 keys {list(meta)}")
if meta["name"] != "test-quality":
    errors.append("P1 name")
if meta["standards"] != STANDARDS:
    errors.append(f"P1 standards {meta['standards']}")
if len(meta["checks"]) != len(NAMES):
    errors.append("P1 four checks")
for i, check in enumerate(meta["checks"]):
    cid = f"TQ{i + 1}"
    want = {"id": cid, "name": NAMES[i], "detection": "judgment", "scopes": ["diff", "unit"], "applies-to": APPLIES}
    if cid in GUARDS:
        want["guard"] = GUARDS[cid]
    if check != want or list(check) != list(want):
        errors.append(f"P1 check {cid}: {check}")

# P3: standards exist
for path in meta["standards"]:
    if not Path(path).exists():
        errors.append(f"P3 {path}")

# P4: every backticked unlit test name exists (am names carry :line and are skipped), and the helpers
both = checklist + "\n" + examples
for name in sorted(set(re.findall(r"`(?:[\w/]+\.py::)?(test_[a-z0-9_]+)(?:\[[^\]]*\])?`", both))):
    if subprocess.run(["grep", "-rqE", rf"def {name}\b", "tests"]).returncode != 0:
        errors.append(f"P4 {name}")
for name in HELPERS:
    if f"`{name}`" in both and subprocess.run(["grep", "-rqE", rf"def {name}\b", "tests"]).returncode != 0:
        errors.append(f"P4 helper {name}")

# P5: every backticked unlit/, tests/, docs/ path exists (strip ::test and :line; skip globs and placeholders)
for raw in sorted(set(re.findall(r"`((?:unlit|tests|docs)/[^`\s]*)`", both))):
    path = re.sub(r"::.*$", "", raw)
    path = re.sub(r":\d+(-\d+)?$", "", path)
    if any(c in path for c in "<*{"):
        continue
    if not Path(path).exists():
        errors.append(f"P5 {raw}")
for name in CLASSES:
    if subprocess.run(["grep", "-rqE", rf"class {name}\b", "unlit", "tests"]).returncode != 0:
        errors.append(f"P5 class {name}")

# P7: one ### section per check, in order, each with the parts in order, then the closing section
if CLOSING not in body:
    errors.append("P7 closing section")
checks_part, _, closing = body.partition(CLOSING)
sections = re.split(r"^### ", checks_part, flags=re.M)[1:]
heads = [s.splitlines()[0] for s in sections]
if heads != [f"TQ{i + 1} {n}" for i, n in enumerate(NAMES)]:
    errors.append(f"P7 heads {heads}")
for section in sections:
    at = [section.find(p) for p in PARTS]
    if -1 in at or at != sorted(at) or section.splitlines()[2].startswith("**"):
        errors.append(f"P7 parts of {section.splitlines()[0]}: {at}")

# P8: examples.md sections in order; sketches and open items labelled
ex = re.split(r"^## ", examples, flags=re.M)[1:]
if [s.splitlines()[0] for s in ex] != [f"TQ{i + 1} {n}" for i, n in enumerate(NAMES)]:
    errors.append(f"P8 heads {[s.splitlines()[0] for s in ex]}")
for s in ex:
    if "```python" in s and "Sketch, not a recorded finding" not in s:
        errors.append(f"P8 unlabelled sketch in {s.splitlines()[0]}")
for para in examples.split("\n\n"):
    if para.startswith(LABELS) and "Status: open" not in para:
        errors.append(f"P8 unlabelled open item: {para[:60]}")

# P9: TQ4 says the contract test is missing and why; guarded checks say their guard lands later
by_id = {s.split()[0]: s for s in sections}
tq4 = by_id.get("TQ4", "")
for phrase in ["no fake and adapter share a contract test", "the profile allows none", "the maintainer"]:
    if phrase not in tq4:
        errors.append(f"P9 TQ4 lacks '{phrase}'")
for cid, phrase in LANDS.items():
    if phrase not in by_id.get(cid, "") or "not a finding of this axis" not in by_id.get(cid, ""):
        errors.append(f"P9 {cid} lacks '{phrase}' or 'not a finding of this axis'")
if "TQ2 has a guard" not in closing or "TQ1, TQ3 and TQ4 have none" not in closing:
    errors.append("P9 closing sentence")

print("\n".join(errors) or "test-quality P1, P3-P9 ok")
sys.exit(1 if errors else 0)
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run python /tmp/aud-2-2-tq-check.py`
Expected: FAIL with `FileNotFoundError: [Errno 2] No such file or directory: '.claude/skills/audit/dimensions/test-quality/CHECKLIST.md'`

- [ ] **Step 3: Write `CHECKLIST.md`**

Create `.claude/skills/audit/dimensions/test-quality/CHECKLIST.md` with exactly this content:

~~~~markdown
---
name: test-quality
description: Audit that every test in `tests/` can fail for a reason — the failure class where no production change would break a test, a test leans on the wall clock, repeats another test's proof or proves its subject at the wrong tier, or runs on a fake that behaves unlike the adapter it stands in for.
principle: Every test names the production change that would make it fail, proves it once at the cheapest tier that can, never waits on or measures time, and runs on stand-ins that answer as the real thing does.
standards: [docs/project/testing.md, docs/project/architecture.md, docs/project/engine-test-map/README.md]
checks:
  - {id: TQ1, name: no-failure-story, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
  - {id: TQ2, name: wall-clock-budget, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**', guard: 'card AUD.1.3 (e3a5abae): no wall-clock assertion in tests/, tests/architecture/'}
  - {id: TQ3, name: duplicate-or-wrong-tier, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
  - {id: TQ4, name: fake-unlike-adapter, detection: judgment, scopes: [diff, unit], applies-to: 'tests/**'}
---

# test-quality

**Principle:** every test names the production change that would make it fail, proves it once at the cheapest tier
that can, never waits on or measures time, and runs on stand-ins that answer as the real thing does.

Why it matters: the engine is ported from `am` with its tests first and changed afterwards, and the roadmap names the
risk: "Porting and redesigning at once hides which of the two broke a test". A test that cannot fail gives that port no
protection, and a test that fails on a slow machine teaches people to rerun it until it passes. This axis is not the
others: `xarch` holds where a test lives and what it imports; domain-correctness (card AUD.2.1) asks whether the
engine's state stays true; parity asks whether `unlit` does what `am` did. This axis asks whether each test proves
something, once, at the right tier, on stand-ins that tell the truth.

`tests/scenario/` is frozen: it is never edited, so a finding there is reported, not fixed.

How to read a finding here: a suspected finding is confirmed by a stated procedure (a test read or run, a production
change made and undone, a fake compared with its adapter), never by impression. A suspicion that a test or a map row
already disproves is rejected, and that proof is cited. A fixed finding becomes a test, or a corrected map or doc line,
so it stays closed.

### TQ1 no-failure-story

A test whose assertions no plausible change to production code would break. It passes today, and it would still pass
if the bug it was written for came back.

**Detection:** judgment

**Guarded:** no guard. `scenario-coverage` (in `uv run xarch check --strict`) holds only that each `Result` variant has
a table row, not that the row can fail. Left to you: all of it.

**Look for:** an assertion that holds whatever the code does: a value the test set itself in `given`, `is not None` on
a value that is never `None`, a length checked with no content; an assertion on what a fake holds when the `Result`
already says it (`docs/project/testing.md`, section 6, the litmus); a call count or call argument asserted on a mock as
the only proof; a spy on a private attribute. `am`'s spy on `Store._conn.close` is the model of what not to copy
(`docs/project/engine-test-map/test_store.md`, Finding 2).

**Confirm by:** naming, in one sentence, the production change that should fail the test. Then make that change in the
working tree, run the test (`uv run pytest <file>::<test> -q`), and undo the change, so that `git diff` shows only what
it showed before. A test that still passes with the change in place is the finding.

**Severity:** high when it is the only test a map row names for an `am` behaviour; medium otherwise.

**Not a finding:** a test whose failure story is a refusal (it fails if the code stops raising); a table row whose
story is the row's `then`.

**Example:** `examples.md`, section TQ1 no-failure-story.

### TQ2 wall-clock-budget

A test that asserts on elapsed time, or whose result depends on how fast the machine is. It passes on the author's
machine and fails under load.

**Detection:** judgment

**Guarded:** card AUD.1.3 (`e3a5abae`) adds a meta-test in `tests/architecture/` that reports an `assert` on a
`time.monotonic()`, `time.time()`, `time.perf_counter()` or `datetime.now()` difference, or on an `elapsed`,
`duration` or `*_seconds` value against a literal, and allows a polling deadline only through one named helper. That
meta-test lands with card AUD.1.3; until it does, its absence is not a finding of this axis. Left to you: a
`time.sleep` used to "let a thread run" before an assertion; a deadline loop written inline instead of through the
helper; a timeout so short the test fails under load; a test that reads the real clock where `FakeClock`
(`tests/fakes/fake_clock.py`) or an injected clock and sleep would do.

**Look for:** `time.sleep`, `time.monotonic`, `datetime.now` or an `Event.wait` in a test body; a `timeout=` given to a
join, a wait or a subprocess; an adapter tested with the real clock or sleep when it can be given its own (`RunsDatabase`
and `BusyRetry` take theirs, so their tests count pauses instead of timing them).

**Confirm by:** naming the step that waits on real time, and showing that the assertion after it depends on that wait
being long enough or short enough.

**Severity:** medium: the test is flaky, not wrong.

**Not a finding:** a wait for a thread or process to reach a state, through the named helper, with no assertion on how
long it took (today `_wait_enqueued` in `tests/modules/runstore/adapters/test_db_run_store.py`); the soak tier
(`tests/soak/`, kept out of `uv run pytest -q` by `norecursedirs` in `pyproject.toml`) holding a run long, as long as it
asserts outcomes, not durations.

**Example:** `examples.md`, section TQ2 wall-clock-budget.

### TQ3 duplicate-or-wrong-tier

Two tests that prove the same behaviour, or a test that proves its subject at a tier whose litmus it fails. A duplicate
doubles the cost of every change to that behaviour; a test at the wrong tier is slower than it needs to be, or proves
less than its tier promises.

**Detection:** judgment

**Guarded:** `xarch`'s `tiers` and `test tree` guards hold where a test lives and what it imports; `no-duplicates` does
not compare tests (`docs/project/testing.md`, section 9). Left to you: whether what a test proves matches its tier, and
whether another test already proves it.

**Look for:** a test whose subject does not match the "tier proves" and "tier litmus" lines that
`uv run xarch where <test path>` prints for it (a unit test that asserts how a port was called is, by the unit litmus,
"testing nothing"); an acceptance or integration test re-proving a rule a unit test already proves; the same assertion
in two files of one tier; a table row and a standalone test with the same `given` and `then`.

**Confirm by:** naming both tests and the one behaviour they share, or quoting the litmus line the test fails.

**Severity:** low for a duplicate; medium for a wrong tier.

**Not a finding:** a duplication the tier's import rule forces and the map records
(`docs/project/engine-test-map/test_contention.md`, Finding 4); an acceptance test that proves the wiring of a
behaviour a unit test proves in full (`docs/project/engine-test-map/test_db.md`, Finding 5).

**Example:** `examples.md`, section TQ3 duplicate-or-wrong-tier.

### TQ4 fake-unlike-adapter

A fake in `tests/fakes/` answers differently from the real adapter of its port, so an integration test passes on a
path production cannot take, or never reaches one it can. The standard is that a fake and its real adapter share one
contract test that both must pass.

**Detection:** judgment

**Guarded:** `stand-ins` (in `uv run xarch check --strict`) holds that each read port has a `Fake<Port>` in
`tests/fakes/`, and the type checker holds the fake's shape (`docs/project/testing.md`, section 8.4). Left to you:
behaviour, which that section accepts as a risk "caught in review".

Today no fake and adapter share a contract test, and the profile allows none to be written: such a test imports a fake
and an adapter in one file, but an adapter's test (unit tier) may not import fakes, and a test of the port tier
(integration) may not import `adapters/`. Allowing it is a profile change, which is the maintainer's to approve. Until
the maintainer decides, report two classes:

- a **divergence**: on an input an integration test feeds it, the fake returns, raises or refuses differently from the
  adapter or from the port's docstring (a fake that accepts a row the adapter's foreign key refuses; a fake that never
  gives the "stop" answer the port documents). Fix the fake, and add the adapter-side test if the adapter's behaviour
  was unproved.
- a **missing contract**: a fake and its adapter exist with no shared contract test. Report one finding per module,
  listing the pairs, addressed to the maintainer. Never "fix" it with a test that breaks a tier rule.

**Look for:** the port's docstring (`unlit/modules/<module>/application/ports/`), the fake (`tests/fakes/fake_<port>.py`)
and the adapter (`unlit/modules/<module>/adapters/`), side by side, on error paths and edge values first.

**Confirm by:** naming the input, the fake's answer and the adapter's answer, the latter from the adapter's test or by
running the adapter.

**Severity:** high for a divergence; low for a missing contract.

**Not a finding:** a fake that is simpler on a path no integration test reaches; a fake that records calls for
assertions where the adapter writes rows, as long as its answers agree.

**Example:** `examples.md`, section TQ4 fake-unlike-adapter.

## What this axis leaves to others

Do not report these here; something else already holds them:

- placement, imports, which tiers may import fakes, the stand-ins rule, `#` comments, skipped or expected-to-fail tests,
  and the pure parts' `uses.never` list: `uv run xarch check --strict`;
- a `Result` variant with no table row: `scenario-coverage`, in the same check;
- a map row naming a test that does not exist: card AUD.1.1's meta-test;
- an `assert` on elapsed time: card AUD.1.3's meta-test.

TQ2 has a guard (card AUD.1.3); TQ1, TQ3 and TQ4 have none.
~~~~

- [ ] **Step 4: Write `examples.md`**

Create `.claude/skills/audit/dimensions/test-quality/examples.md` with exactly this content:

~~~~markdown
# test-quality — examples

Each example says what went wrong, where, the fix, and the test or map line that now proves it. An example of
something that was already right is marked "positive" and says what to copy. An item the map flags for the maintainer
carries "Status: open" and is not a confirmed finding.

## TQ1 no-failure-story

Positive: a spy replaced by behaviour. `am`'s `test_close_closes_the_connection_after_the_writer_has_stopped:2105`
spied `Store._conn.close` (`docs/project/engine-test-map/test_store.md`, Finding 2). `unlit` proves the same thing by
what happens: the writer thread is joined, then the writing connection reports closed. Copy this: assert the state a
change leaves, not the call that made it. Proved by `test_close_stops_the_writer_and_closes_both_connections`
(`tests/modules/runstore/adapters/test_db_run_store.py`).

Positive: eighteen delegation spies left behind. `am`'s eighteen delegation ids checked, by a spy, that `Store`
forwarded each call to a leaf (`docs/project/engine-test-map/test_leases.md`, Finding 4). The row stays `left`, a spy
being what this repository's rules forbid, and each delegation is proved by what the store writes, starting with
`test_a_first_take_lease_writes_one_lease_acquired_event` (`tests/modules/runstore/adapters/test_db_run_store.py`).
Copy this: when the old test was a spy, prove the outcome and leave the spy behind.

Positive: the fence proved through `record_*`. A store that lost its lease must write nothing, and `unlit` proves it by
recording through such a store and reading back that no event and no row landed
(`docs/project/engine-test-map/test_store.md`, Finding 1). Proved by
`test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row`
(`tests/modules/runstore/adapters/test_db_run_store.py`).

## TQ2 wall-clock-budget

Positive: an injected clock and sleep. `RunsDatabase` (`unlit/modules/runstore/adapters/runs_database.py`) is given
the WAL retry's clock and sleep, and `BusyRetry` (`unlit/modules/runstore/adapters/busy_retry.py`) its clock, sleep and
random draw, so their tests count pauses instead of timing them (`docs/project/engine-test-map/test_db.md`, Findings 3
and 8). Copy this: give the code its clock and sleep, and assert on the pauses it asked for.

Positive: the soak tests run by hand. `tests/soak/` holds a run long on purpose; `norecursedirs` in `pyproject.toml`
keeps it out of `uv run pytest -q`, and it is run with `uv run pytest tests/soak -q`
(`docs/project/engine-test-map/test_contention.md`, Finding 2).

Positive: one helper waits for the writer thread. `_wait_enqueued`
(`tests/modules/runstore/adapters/test_db_run_store.py`) polls until the store holds the jobs, under a deadline, and
nothing asserts how long that took. Card AUD.1.3's meta-test makes a named helper like it the only allowed form of a
polling deadline.

## TQ3 duplicate-or-wrong-tier

Duplication forced by the tier, recorded, so not a finding. A soak test may import only `adapters/` and `bootstrap/`,
so `tests/soak/runstore/test_contention.py` writes with its own `_write_story` and checks
`sqlite_errorcode == SQLITE_BUSY`, where `immediate` and `is_busy` are proved in
`tests/modules/runstore/adapters/test_runs_database.py` and `tests/modules/runstore/adapters/test_busy_retry.py`
(`docs/project/engine-test-map/test_contention.md`, Finding 4). Status: open, the maintainer's call; the map records
it, so an audit cites that finding instead of reporting it again.

Positive: the acceptance test proves only the wiring. `tests/acceptance/test_status.py::test_status` row
`newer-runs-db` seeds `data/unlit/runs.db`, and the built app refuses that file by name, which proves `runs.db` is
opened beside `unlit.db` (`docs/project/engine-test-map/test_db.md`, Finding 5). Copy this: an acceptance row proves
one piece of wiring, not the rule the lower tiers already prove.

## TQ4 fake-unlike-adapter

Missing contract, today's state. `FakePolls` (`tests/fakes/fake_polls.py`) and `SleepingPolls`
(`unlit/modules/runstore/adapters/sleeping_polls.py`) both stand for the port `Polls`
(`unlit/modules/runstore/application/ports/polls.py`), whose docstring says `wait` pauses and returns `True`, or
returns `False`, without pausing, once the stream must stop polling. Both agree: `FakePolls` answers `True` while it
has actions left, `SleepingPolls` while it is under `max_polls`, and each then answers `False` without sleeping. That
agreement is what a contract test would pin, and none exists: `test_sleeping_polls`
(`tests/modules/runstore/adapters/test_sleeping_polls.py`) proves the adapter side only. Status: open, the
maintainer's call, because the profile allows no test that imports both.

Missing contract: `FakeCardRepo` (`tests/fakes/fake_card_repo.py`) and `DbCardRepo`
(`unlit/modules/board/adapters/db_card_repo.py`) share the port `CardRepo`
(`unlit/modules/board/application/ports/card_repo.py`) and no contract test;
`tests/modules/board/adapters/test_db_card_repo.py` proves the adapter side only. Status: open, the maintainer's call.

The risk a divergence carries. The store's `SqliteClient` (`unlit/infra/sql/client.py`) enforces the `projects`
foreign key, so the adapters refuse a comment, a lease or a control request naming no `projects` row, where `am` stored
it (`docs/project/engine-test-map/test_outbox.md`, Finding 3; `docs/project/engine-test-map/test_leases.md`,
Finding 3). No fake of these adapters exists yet, because `DbOutbox` and `DbLeases` have no port (`test_outbox.md`,
Finding 1; `test_leases.md`, Finding 1). When the first such port lands, its fake must refuse the same row, or an
integration test will pass on a write production refuses. The adapter side is proved by
`test_enqueue_comment_refuses_a_project_with_no_row` (`tests/modules/runstore/adapters/test_db_outbox.py`),
`test_take_lease_refuses_a_project_with_no_row` and `test_add_control_refuses_a_project_with_no_row`
(`tests/modules/runstore/adapters/test_db_leases.py`).
~~~~

- [ ] **Step 5: Re-read each quoted finding in its map (P6)**

Run:

```bash
cd docs/project/engine-test-map
for pair in test_store:1 test_store:2 test_leases:1 test_leases:3 test_leases:4 test_db:3 test_db:5 test_db:8 test_contention:2 test_contention:4 test_outbox:1 test_outbox:3; do
  f=${pair%%:*}; n=${pair##*:}
  echo "== $f.md Finding $n"
  awk -v n="$n" '/^## Findings/{p=1;next} /^## /{p=0} p && $0 ~ "^"n"\\. "{print; exit}' "$f.md"
done
cd -
```

Expected, first line of each: `test_store` 1 "The fence, the closed store and the writer thread are proved…", 2 "`:2105` spied `Store._conn.close`…"; `test_leases` 1 "No production code uses `DbLeases` yet…", 3 "`SqliteClient` enforces `project_id REFERENCES projects(id)` on `run_leases`…", 4 "`am:431`'s check … and `am:670`'s eighteen delegation…"; `test_db` 3 "The WAL retry's clock and sleep are injected…", 5 "`_runstore` in `unlit/bootstrap/app.py…`" (the `newer-runs-db` wiring), 8 "The retry budget … and the clock, sleep and random draw are given to `BusyRetry`…"; `test_contention` 2 "The soak tests are outside `uv run pytest -q`…", 4 "A soak test may import only `adapters/` and `bootstrap/`…"; `test_outbox` 1 "No production code uses `DbOutbox` yet…", 3 "`SqliteClient` enforces `board_comments.project_id`'s foreign key…". If one differs, correct the number in `examples.md` (or drop the citation) before going on.

- [ ] **Step 6: Run the check script to see it pass**

Run: `uv run python /tmp/aud-2-2-tq-check.py`
Expected: `test-quality P1, P3-P9 ok`, exit 0. Then read both files once end to end (P7 and P8 "and read"; P9 "read"): the TQ4 section states plainly that no shared contract test exists and that the profile allows none; the TQ2 section says its guard lands with card AUD.1.3.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all three green. If one is red, stop and report it: nothing this task touches is in their scope.

- [ ] **Step 8: Commit**

```bash
git check-ignore -v .claude/skills/audit/dimensions/test-quality/CHECKLIST.md || true   # expect no output
git add .claude/skills/audit/dimensions/test-quality/CHECKLIST.md .claude/skills/audit/dimensions/test-quality/examples.md
git status --short   # only these two files staged (A); nothing else modified
git commit -m "$(cat <<'MSG'
AUD.2.2: test-quality audit axis (checklist and examples)

Four judgment checks, TQ1 to TQ4, over tests/: a test with no failure
story, a wall-clock budget (guarded by card AUD.1.3 once it lands),
duplicate or wrong-tier coverage, and a fake unlike its adapter. TQ4
says plainly that no fake and adapter share a contract test and the
profile allows none: the maintainer's call.

<the attribution line the session gives, verbatim; replace this line>
MSG
)"
```

(If `git check-ignore` printed a rule, use `git add -f` and add a line saying so to the message.)

---

### Task 2: The parity axis

**Files:**
- Create: `.claude/skills/audit/dimensions/parity/CHECKLIST.md`
- Create: `.claude/skills/audit/dimensions/parity/examples.md`
- Scratch (not committed): `/tmp/aud-2-2-pa-check.py`

**Interfaces:**
- Consumes: the name of test-quality's check TQ1 (`no-failure-story`, Task 1), cited in the closing section. Names cited (all verified while planning): map rows `docs/project/engine-test-map/test_cli.md` lines 176-208 (`` `run`: milestone 5 `` at 176-178, `` `resume`: milestone 5 `` at 189-208, line 192 `test_not_resumable_is_a_cli_error_and_rides_the_handled_tuple:461` with note "milestone 5" only); `docs/project/engine-test-map/README.md` lines 1-4 (purpose) and 52-53 (`test_declared.md`, `test_integrate.md`, `test_task.md` left whole for milestone 4); map findings `test_cli.md` 6, `test_db.md` 2, `test_contention.md` 3, `test_outbox.md` 1 and 3, `test_leases.md` 3, `test_backup.md` 1; `docs/project/engine-deviations.md` sections "The writer's busy timeout is 250 ms" (recording `store_busy_exit_3`, commit `78fa7bf`) and "A naive `now` given to `backup_path` is UTC" ("No `am` test and no recording pins it"), each with bullets **`am`.**, **`unlit`.**, **Differs from.**, **Commit.**, **Milestone 5.**; `docs/roadmap.html` `roadmap-data` keys `stopped`, `stand`, `phases`, `decisions`, and decision `Q3` ("Does unlit run audits?", answer "No. Audits stay something the owner starts by hand; they can be a later roadmap. (2026-11-28)"); `tests/scenario/TEST_MAP.md`, `tests/scenario/NOT_RECORDED.md`, `tests/scenario/recordings/store_busy_exit_3.json`; `SqliteClient`, `DbOutbox`; tests `test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting` (`tests/modules/runstore/adapters/test_db_run_store.py`), `test_enqueue_comment_refuses_a_project_with_no_row` (`tests/modules/runstore/adapters/test_db_outbox.py`), `test_take_lease_refuses_a_project_with_no_row` and `test_add_control_refuses_a_project_with_no_row` (`tests/modules/runstore/adapters/test_db_leases.py`); `grep -rn DbOutbox unlit` finds it only under `unlit/modules/runstore/adapters/`.
- Produces: the two files, read by the audit workflow of story S3 (card `9fc7ec85`).

- [ ] **Step 1: Write the check script (the failing test)**

Create `/tmp/aud-2-2-pa-check.py` (outside the repo; it is not committed):

```python
"""P2-P9 for card baa3ac9e, the parity axis. Run from the repository root."""

import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(".claude/skills/audit/dimensions/parity")
APPLIES = "docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md"
NAMES = ["unaccounted-behaviour", "unlisted-deviation", "docs-unlike-code"]
GUARDS = {
    "PA1": "card AUD.1.1 (42bb1425): every test-map row names a test that exists, tests/architecture/",
    "PA3": "card AUD.1.2 (2fde2a40): every Findings entry names what closes it, tests/architecture/",
}
LANDS = {"PA1": "lands with card AUD.1.1", "PA3": "lands with card AUD.1.2"}
STANDARDS = [
    "docs/project/engine-test-map/README.md",
    "docs/project/engine-deviations.md",
    "tests/scenario/TEST_MAP.md",
    "tests/scenario/NOT_RECORDED.md",
]
CLASSES = ["SqliteClient", "DbOutbox"]
PARTS = [
    "**Detection:** judgment", "**Guarded:**", "**Look for:**", "**Confirm by:**",
    "**Severity:**", "**Not a finding:**", "**Example:**",
]
LABELS = ("Candidate", "Missing contract", "Weak note", "Duplication forced")
CLOSING = "## What this axis leaves to others"
errors: list[str] = []

checklist = (ROOT / "CHECKLIST.md").read_text()
examples = (ROOT / "examples.md").read_text()

# P2: frontmatter
if not checklist.startswith("---\n"):
    errors.append("P2 no frontmatter")
_, front, body = checklist.split("---\n", 2)
meta = yaml.safe_load(front)
if list(meta) != ["name", "description", "principle", "standards", "checks"]:
    errors.append(f"P2 keys {list(meta)}")
if meta["name"] != "parity":
    errors.append("P2 name")
if meta["standards"] != STANDARDS:
    errors.append(f"P2 standards {meta['standards']}")
if len(meta["checks"]) != len(NAMES):
    errors.append("P2 three checks")
for i, check in enumerate(meta["checks"]):
    cid = f"PA{i + 1}"
    want = {"id": cid, "name": NAMES[i], "detection": "judgment", "scopes": ["diff", "unit"], "applies-to": APPLIES}
    if cid in GUARDS:
        want["guard"] = GUARDS[cid]
    if check != want or list(check) != list(want):
        errors.append(f"P2 check {cid}: {check}")

# P3: standards exist
for path in meta["standards"]:
    if not Path(path).exists():
        errors.append(f"P3 {path}")

# P4: every backticked unlit test name exists (am names carry :line and are skipped)
both = checklist + "\n" + examples
for name in sorted(set(re.findall(r"`(?:[\w/]+\.py::)?(test_[a-z0-9_]+)(?:\[[^\]]*\])?`", both))):
    if subprocess.run(["grep", "-rqE", rf"def {name}\b", "tests"]).returncode != 0:
        errors.append(f"P4 {name}")

# P5: every backticked unlit/, tests/, docs/ path exists (strip ::test and :line; skip globs and placeholders)
for raw in sorted(set(re.findall(r"`((?:unlit|tests|docs)/[^`\s]*)`", both))):
    path = re.sub(r"::.*$", "", raw)
    path = re.sub(r":\d+(-\d+)?$", "", path)
    if any(c in path for c in "<*{"):
        continue
    if not Path(path).exists():
        errors.append(f"P5 {raw}")
for name in CLASSES:
    if subprocess.run(["grep", "-rqE", rf"class {name}\b", "unlit", "tests"]).returncode != 0:
        errors.append(f"P5 class {name}")
for recording in ["store_busy_exit_3"]:
    if not Path(f"tests/scenario/recordings/{recording}.json").exists():
        errors.append(f"P5 recording {recording}")

# P7: one ### section per check, in order, each with the parts in order, then the closing section
if CLOSING not in body:
    errors.append("P7 closing section")
checks_part, _, closing = body.partition(CLOSING)
sections = re.split(r"^### ", checks_part, flags=re.M)[1:]
heads = [s.splitlines()[0] for s in sections]
if heads != [f"PA{i + 1} {n}" for i, n in enumerate(NAMES)]:
    errors.append(f"P7 heads {heads}")
for section in sections:
    at = [section.find(p) for p in PARTS]
    if -1 in at or at != sorted(at) or section.splitlines()[2].startswith("**"):
        errors.append(f"P7 parts of {section.splitlines()[0]}: {at}")

# P8: examples.md sections in order; sketches and open items labelled
ex = re.split(r"^## ", examples, flags=re.M)[1:]
if [s.splitlines()[0] for s in ex] != [f"PA{i + 1} {n}" for i, n in enumerate(NAMES)]:
    errors.append(f"P8 heads {[s.splitlines()[0] for s in ex]}")
for s in ex:
    if "```python" in s and "Sketch, not a recorded finding" not in s:
        errors.append(f"P8 unlabelled sketch in {s.splitlines()[0]}")
for para in examples.split("\n\n"):
    if para.startswith(LABELS) and "Status: open" not in para:
        errors.append(f"P8 unlabelled open item: {para[:60]}")

# P9: guarded checks say their guard lands later; the closing sentence names guarded and unguarded checks
by_id = {s.split()[0]: s for s in sections}
for cid, phrase in LANDS.items():
    if phrase not in by_id.get(cid, "") or "not a finding of this axis" not in by_id.get(cid, ""):
        errors.append(f"P9 {cid} lacks '{phrase}' or 'not a finding of this axis'")
if "PA1 and PA3 have a guard for one half each" not in closing or "PA2 has none" not in closing:
    errors.append("P9 closing sentence")

print("\n".join(errors) or "parity P2-P9 ok")
sys.exit(1 if errors else 0)
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run python /tmp/aud-2-2-pa-check.py`
Expected: FAIL with `FileNotFoundError: [Errno 2] No such file or directory: '.claude/skills/audit/dimensions/parity/CHECKLIST.md'`

- [ ] **Step 3: Write `CHECKLIST.md`**

Create `.claude/skills/audit/dimensions/parity/CHECKLIST.md` with exactly this content:

~~~~markdown
---
name: parity
description: Audit that `unlit` and `am` part ways only where the record says so — the failure class where an `am` behaviour that no recording or `unlit` test proves has no map row to account for it, a deviation from `am` is not listed with the recording it differs from, or a doc or the roadmap says something the code does not do.
principle: Every `am` behaviour is proved in `unlit`, left with a reason and the milestone that brings it, or listed as a deviation, and every doc says what the code does today.
standards: [docs/project/engine-test-map/README.md, docs/project/engine-deviations.md, tests/scenario/TEST_MAP.md, tests/scenario/NOT_RECORDED.md]
checks:
  - {id: PA1, name: unaccounted-behaviour, detection: judgment, scopes: [diff, unit], applies-to: 'docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md', guard: 'card AUD.1.1 (42bb1425): every test-map row names a test that exists, tests/architecture/'}
  - {id: PA2, name: unlisted-deviation, detection: judgment, scopes: [diff, unit], applies-to: 'docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md'}
  - {id: PA3, name: docs-unlike-code, detection: judgment, scopes: [diff, unit], applies-to: 'docs/project/engine-test-map/**, docs/project/engine-deviations.md, docs/roadmap.html, docs/project/*.md', guard: 'card AUD.1.2 (2fde2a40): every Findings entry names what closes it, tests/architecture/'}
---

# parity

**Principle:** every `am` behaviour is proved in `unlit`, left with a reason and the milestone that brings it, or
listed as a deviation, and every doc says what the code does today.

Why it matters: the port's promise is `am`'s behaviour, unchanged unless the maintainer chose a fix. The engine test
maps and the deviations list are how the maintainer lands each milestone (`docs/project/engine-test-map/README.md`,
lines 1-4), so a silent gap or a stale line misleads the person deciding. This axis is not the others: `xarch` holds
where code lives and what it imports; test-quality asks whether a named test can fail; domain-correctness (card
AUD.2.1) asks whether the engine's state stays true. This axis asks whether the record (the maps, the deviations list,
the docs and the roadmap) matches what `unlit` does and what `am` did.

The recordings live in `tests/scenario/recordings/` and are never edited: a finding against one is fixed in the map,
the deviations list or the code, never in the recording.

How to read a finding here: a suspected finding is confirmed by a stated procedure (a row or line quoted, and the test,
recording, `am` source at commit `74cc2a0` or `git log` entry that contradicts it), never by impression. A suspicion
that a map row, a deviation section or a test already answers is rejected, and that proof is cited. A fixed finding
becomes a corrected map row, deviation section or doc line, and a test where the code changed, so it stays closed.

### PA1 unaccounted-behaviour

An `am` behaviour of the code a milestone brought over that no `unlit` test and no recording proves, and that no
`left` row accounts for with a reason and the milestone that brings it.

**Detection:** judgment

**Guarded:** card AUD.1.1 (`42bb1425`) adds a meta-test in `tests/architecture/` that reports a map row whose verdict is
not `left` and whose `unlit test` cell names a test that does not exist. That meta-test lands with card AUD.1.1; until
it does, its absence is not a finding of this axis. Left to you, everything but existence:

- (a) a `left` row whose note has no reason, or neither a milestone nor a "never" reason (not brought over, by design,
  or held by `xarch check --strict`);
- (b) a `left` row whose milestone is already done, per `docs/roadmap.html`;
- (c) a `moved`, `reshaped` or `carried` row whose named test exists but proves something else, since the guard checks
  existence only;
- (d) an `am` test file of brought-over code with no map file, or an `am` behaviour that neither a recording
  (`tests/scenario/TEST_MAP.md`) nor a map row names.

**Look for:** the `## Tests` table of each map in `docs/project/engine-test-map/` (columns
`am test | verdict | unlit test | note`), its `## Findings`, and the README's count table; the roadmap's `phases` for
the milestones that are done; `tests/scenario/TEST_MAP.md` and `tests/scenario/NOT_RECORDED.md` for what the
recordings cover.

**Confirm by:** quoting the row, or naming the `am` test and showing that no map, recording or `unlit` test covers it.
For (c), read the named test and say what it proves instead.

**Severity:** medium for (a) and (b); high for (c) and (d).

**Not a finding:** a whole file left with its reason and milestone given once, in the map's `Findings` or the README
(`test_task.md`, `test_declared.md` and `test_integrate.md`, left for milestone 4 in
`docs/project/engine-test-map/README.md`, lines 52-53); a "never" reason with no milestone (`test_cli.md`, Finding 6:
the `MigrationRequiredError` rows, "None, by design"); a note "as above" or "the same" under a row that has both.

**Example:** `examples.md`, section PA1 unaccounted-behaviour.

### PA2 unlisted-deviation

`unlit` prints or does something other than `am` on purpose, and `docs/project/engine-deviations.md` has no section for
it, or its section does not name what it differs from. Milestone 5's replay of the recordings then fails on a
difference no one wrote down.

**Detection:** judgment

**Guarded:** no guard. Left to you: all of it.

**Look for:** a map finding that says `am` did otherwise and was changed ("`am` never did", "differs from the
recording", "Flagged for the maintainer" on a behaviour change); a section of `docs/project/engine-deviations.md`
missing one of its five bullets (**`am`.**, **`unlit`.**, **Differs from.**, **Commit.**, **Milestone 5.**); a
**Differs from.** that names no recording and no `am` test and does not say that none pins it.

**Confirm by:** naming the `am` behaviour (an `am` test, a recording in `tests/scenario/recordings/`, or `am` source at
commit `74cc2a0`) and the `unlit` code or test that differs.

**Severity:** high when the difference shows in an output a recording holds, since milestone 5's replay will fail on
it; medium otherwise.

**Not a finding:** a difference in internal shape that no output shows and that the map marks "None, by design"
(`test_db.md`, Finding 2: `open_db` has no `root`); a deviation listed with "No `am` test and no recording pins it"
(section "A naive `now` given to `backup_path` is UTC" of `docs/project/engine-deviations.md`).

**Example:** `examples.md`, section PA2 unlisted-deviation.

### PA3 docs-unlike-code

A line of `docs/project/*.md`, of a map, or of `docs/roadmap.html` states what the code does, and the code does
something else.

**Detection:** judgment

**Guarded:** card AUD.1.2 (`2fde2a40`) adds a meta-test in `tests/architecture/` that reports a map `Findings` entry
with no closing statement (`Closed by …`, `Milestone N`, `None, by design`, or the maintainer's call). That meta-test
lands with card AUD.1.2; until it does, its absence is not a finding of this axis. Left to you: whether the closing is
still true, and whether the prose and the roadmap match `main`.

**Look for:** a closing that later work overtook: "No production code uses `DbOutbox` yet" after a caller lands; a
`Milestone 5` finding whose milestone is done; the README's count table after a map changes. In `docs/roadmap.html`,
the `stopped`, `stand`, `phases` and `decisions` entries of the `roadmap-data` JSON.

**Confirm by:** quoting the line and showing the code, test or `git log` entry that contradicts it.

**Severity:** medium; high when the line is one the maintainer acts on to land a milestone (a map's `Findings`, the
roadmap's `stopped`).

**Not a finding:** a line about a milestone not yet started that describes the plan and is worded as a plan.

**Example:** `examples.md`, section PA3 docs-unlike-code.

## What this axis leaves to others

Do not report these here; something else already holds them:

- code placement and imports: `uv run xarch check --strict`;
- a map row naming a test that does not exist: card AUD.1.1's meta-test;
- a `Findings` entry with no closing statement: card AUD.1.2's meta-test;
- whether a named test can fail: test-quality, TQ1 no-failure-story;
- the replay of the recordings itself: the scenario tier, `tests/scenario/`, which is frozen.

PA1 and PA3 have a guard for one half each (cards AUD.1.1 and AUD.1.2); PA2 has none.
~~~~

- [ ] **Step 4: Write `examples.md`**

Create `.claude/skills/audit/dimensions/parity/examples.md` with exactly this content:

~~~~markdown
# parity — examples

Each example says what went wrong, where, the fix, and the test or map line that now proves it. An example of
something that was already right is marked "positive" and says what to copy. An item the map flags for the maintainer,
or one this axis would raise today, carries "Status: open" and is not a confirmed finding.

## PA1 unaccounted-behaviour

Positive: each `left` row names its command and milestone. The rows of `am`'s `run` and `resume` helpers in
`docs/project/engine-test-map/test_cli.md` (lines 176-208) are `left` with the note `` `run`: milestone 5 `` or
`` `resume`: milestone 5 ``. Copy this: the note says what brings the behaviour and when.

Weak note: `test_not_resumable_is_a_cli_error_and_rides_the_handled_tuple:461`
(`docs/project/engine-test-map/test_cli.md`, line 192) is `left` with the note "milestone 5" and no reason, between
`resume` rows. Its neighbours imply the reason, so the severity is low. Fix: correct the note to
`` `resume`: milestone 5 `` when the map is next edited. Status: open; card AUD.2.2 reports it and does not edit the map.

Positive: a "never" reason with no milestone. `test_cli.md`, Finding 6: the `MigrationRequiredError` rows are `left`
because no legacy database exists in `unlit`, "None, by design".

Positive: whole files left once. `test_task.md`, `test_declared.md` and `test_integrate.md` are `left` as a whole, for
milestone 4, and the README says so once (`docs/project/engine-test-map/README.md`, lines 52-53). Copy this: when a whole
file waits for a milestone, say it once rather than on every row.

## PA2 unlisted-deviation

Positive: a deviation listed with the recording it differs from. `docs/project/engine-test-map/test_contention.md`,
Finding 3, was closed by commit `78fa7bf`, and the section "The writer's busy timeout is 250 ms" of
`docs/project/engine-deviations.md` names the recording `store_busy_exit_3`, the commit, and what milestone 5's replay
must expect. Proved by `test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting`
(`tests/modules/runstore/adapters/test_db_run_store.py`). Copy this: one section per deviation, naming the recording or
`am` test it differs from.

Candidate: foreign keys `am` never had. `SqliteClient` enforces the `projects` foreign key on `board_comments`,
`run_leases`, `run_claims` and `run_controls`, so `unlit` refuses a row naming no `projects` row where `am` stored it
(`docs/project/engine-test-map/test_outbox.md`, Finding 3; `docs/project/engine-test-map/test_leases.md`, Finding 3).
`docs/project/engine-deviations.md` has no section for it. Status: open, the maintainer's call ("Flagged for the
maintainer"); if it is kept, it gets a section. Proof: `test_enqueue_comment_refuses_a_project_with_no_row`
(`tests/modules/runstore/adapters/test_db_outbox.py`), `test_take_lease_refuses_a_project_with_no_row` and
`test_add_control_refuses_a_project_with_no_row` (`tests/modules/runstore/adapters/test_db_leases.py`).

Candidate: `backup`'s text. The refusal message starts `unlit backup refused` and the `--out` help names
`unlit-<UTC stamp>.db`, while `contract_backup.json` keeps `am`'s text
(`docs/project/engine-test-map/test_backup.md`, Finding 1). `docs/project/engine-deviations.md` has no section for it.
Status: open, the maintainer's call ("story S6's outside proof maps it").

## PA3 docs-unlike-code

Candidate: the roadmap's decision Q3. In `docs/roadmap.html` (the `decisions` list of `roadmap-data`, id `Q3`), the
question "Does unlit run audits?" is answered "No. Audits stay something the owner starts by hand; they can be a later
roadmap." The audit milestone adds an audit suite and a rule that runs it when a milestone finishes. Status: open;
reported in card AUD.2.2's result note, not edited there.

Positive: a closing that is still true. `docs/project/engine-test-map/test_outbox.md`, Finding 1, says "No production
code uses `DbOutbox` yet"; `grep -rn DbOutbox unlit` finds it only in `unlit/modules/runstore/adapters/`. Copy this:
re-run the check a closing rests on before trusting it.
~~~~

- [ ] **Step 5: Re-read each quoted finding and line (P6)**

Run:

```bash
cd docs/project/engine-test-map
for pair in test_cli:6 test_db:2 test_contention:3 test_outbox:1 test_outbox:3 test_leases:3 test_backup:1; do
  f=${pair%%:*}; n=${pair##*:}
  echo "== $f.md Finding $n"
  awk -v n="$n" '/^## Findings/{p=1;next} /^## /{p=0} p && $0 ~ "^"n"\\. "{print; exit}' "$f.md"
done
sed -n '176p;192p;208p' test_cli.md | cut -c1-80
sed -n '1,4p;52,53p' README.md
cd -
grep -n "^## " docs/project/engine-deviations.md
grep -o '"id": *"Q3"[^}]*' docs/roadmap.html
grep -rln DbOutbox unlit
```

Expected: `test_cli` 6 "`MigrationRequiredError` rows are `left`…"; `test_db` 2 "`open_db` has no `root`…"; `test_contention` 3 "`am` patched `BUSY_TIMEOUT_SECONDS`…" (closed by commit `78fa7bf` further down); `test_outbox` 1 "No production code uses `DbOutbox` yet…", 3 "`SqliteClient` enforces `board_comments.project_id`'s foreign key…"; `test_leases` 3 "`SqliteClient` enforces `project_id REFERENCES projects(id)` on `run_leases`, `run_claims` and `run_controls`…"; `test_backup` 1 "The text speaks as `unlit`…"; line 176 a `run`: milestone 5 row, 192 the `test_not_resumable_…:461` row ending `| milestone 5 |`, 208 a `resume`: milestone 5 row; README 1-4 the map's purpose ("The maintainer reads the map to land each milestone"), 52-53 the three files left for milestone 4; deviation sections include "The writer's busy timeout is 250 ms" and "A naive `now` given to `backup_path` is UTC"; Q3's answer starts "No. Audits stay something the owner starts by hand"; every `DbOutbox` file is under `unlit/modules/runstore/adapters/`. If one differs, correct the citation in the file (or drop it) before going on.

- [ ] **Step 6: Run the check script to see it pass**

Run: `uv run python /tmp/aud-2-2-pa-check.py`
Expected: `parity P2-P9 ok`, exit 0. Then read both files once end to end (P7 and P8 "and read"): PA1 and PA3 each say their guard lands with its card; every candidate says "Status: open".

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all three green. If one is red, stop and report it: nothing this task touches is in their scope.

- [ ] **Step 8: Commit**

```bash
git check-ignore -v .claude/skills/audit/dimensions/parity/CHECKLIST.md || true   # expect no output
git add .claude/skills/audit/dimensions/parity/CHECKLIST.md .claude/skills/audit/dimensions/parity/examples.md
git status --short   # only these two files staged (A); nothing else modified
git commit -m "$(cat <<'MSG'
AUD.2.2: parity audit axis (checklist and examples)

Three judgment checks, PA1 to PA3, over the engine test maps, the
deviations list, the docs and the roadmap: an am behaviour nothing
accounts for (guarded in part by card AUD.1.1), a deviation not listed,
and a doc unlike the code (guarded in part by card AUD.1.2). Open
candidates (foreign keys, backup text, roadmap Q3) are labelled, not
fixed.

<the attribution line the session gives, verbatim; replace this line>
MSG
)"
```

(If `git check-ignore` printed a rule, use `git add -f` and add a line saying so to the message.)
<!-- task-pipeline: validated -->
