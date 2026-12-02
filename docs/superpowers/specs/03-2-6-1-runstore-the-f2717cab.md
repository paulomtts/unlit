# 03.2.6.1 runstore: the outside proof from the recordings — spec

Card `f2717cab`, milestone 2 (`runstore`) of phase 03, story S6 (`0dc20d82`). It builds on the whole store and the
five read commands of stories S1-S5 (`status`, `runs`, `events`, `logs`, `watch`, `backup`), all done. It adds no
product code. It adds tests, one test-support file and one map page.

- Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design*, by line.
- Recordings: `tests/scenario/recordings/*.json` (71 files; `seams/` is not part of this card). Their format is in
  `tests/scenario/README.md` l. 102-137 and their masks in l. 196-272 and `tests/scenario/masking.py`. They are
  read, never edited.
- Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`. It is not needed here
  except as the author of the recordings. It is never edited, imported or installed.

## Intent

Design §7 l. 172 names the proof for milestone 2: "a recording's events are loaded into the new store and the read
commands' output is compared with what `am` printed". This card delivers that proof for every recording that can be
driven this way. It covers the end-of-scenario reads `status`, `runs`, `events` and `logs`. Each recording that
cannot be driven is listed with its reason, not forced.

What the card proves, for each driven recording:

> The recording's events are written into a fresh `runs.db` through the store, and the store rebuilds the projection
> from them. Then `unlit`'s `status`, `runs`, `events` and `logs`, asked what `am` was asked, return the `data` that
> `am` printed. The comparison is exact, after the masks are undone and redone and `am`'s name is changed to
> `unlit`.

## Inherited constraints

| Constraint | Source |
|---|---|
| Milestone 2's outside proof: a recording's events loaded into the new store, the read commands' output compared with what `am` printed | design §7 l. 172; card |
| The recordings of milestone 0 are frozen; no later run edits them | design §2 l. 45; §7 l. 192; §8 l. 230-231; card |
| Recordings are masked (ids, times, temporary paths, pids, hosts) with named, narrow masks | design §8 l. 221-224; §11 l. 267 |
| The engine speaks as `unlit`: `am`, `AM_`, `am-key:` become `unlit`, `UNLIT_`, `unlit-key:` in text a person sees; no other word changes | design §5 l. 112-116; card |
| The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and exit codes 0, 1 and 3 are frozen | design §5; card |
| `runstore`'s database is `runs.db`; it answers `status`, `runs`, `events`, `watch`, `logs` | design §6 l. 131, 144; card |
| A seam or recording that cannot be driven from outside without reaching into private parts is listed and skipped, not forced | design §7 l. 197-198; card ("listed in a map section `Not proved`") |
| Tests are reshaped into this repository's tiers; the profile gains no tier for carried tests; no private names; nothing skipped or xfailed; no wall-clock assertion | design §7 l. 177-181; card |
| A behaviour no `unlit` test proves is a finding, not a footnote | design §7 l. 186-191; card |
| No `#` comments; contract-only docstrings; no guard, gate, profile entry or existing test is loosened | card; `AGENTS.md` |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of every task | card |

## The rule that blocks the card as written, and the design that keeps to it

The card asks for one test in this module's tests that loads events "through the store" and compares "the same
envelope and data". `uv run xarch where` shows that no tier allows both:

| Path | Tier | Can load through the store (`adapters/`) | Can build the printed `data` (`application/`) |
|---|---|---|---|
| `tests/modules/runstore/adapters/test_*.py` | unit | yes | no: may not import `application/controller.py`, `services/` or `logic/` |
| `tests/modules/runstore/application/test_*.py` | integration | no: may not import `adapters/`; its ports are `tests/fakes/` | yes |
| `tests/acceptance/test_*.py` | acceptance | no: may import only `bootstrap/`; loading would be hand-written SQL into the projection tables | yes, the whole envelope |
| `tests/modules/runstore/test_*.py` | none ("lies in no tier") | n/a | n/a |

Writing the projection tables with raw SQL in an acceptance test would duplicate `rebuild_from_events` in test code.
It would also contradict "through the store". The profile is not changed (`AGENTS.md`). The proof is therefore split
across two tests in this module's tests. One shared support file joins them, and the two halves form a chain:

1. **Load** (unit tier, `adapters/`). The store loads the recording's events and rebuilds the projection. Its
   readers then answer with reads equal to the **recorded view**: a domain read the support file builds from what
   `am` printed.
2. **Print** (integration tier, `application/`). The real `RunstoreController`, with its real services and logic, is
   given the recorded view by `tests/fakes/` readers. Its `…Shown.data`, printed as the CLI prints it, equals what
   `am` printed.

The store's read equals the recorded view, and the controller prints the recorded view as `am` printed it. So the
controller prints the store's read as `am` printed it. The last link adds `{"ok": true, "data": …}` and exit 0
(`unlit/cli/terminal.py:54-57` `engine_show`). The existing acceptance tests `tests/acceptance/test_status.py`,
`test_runs.py`, `test_events.py` and `test_logs.py` already prove it for each command. This card checks it only
against the recording's `ok` and `exit_code` (B6). The split is flagged for the maintainer (Calls flagged, 1).

## Placement

Each row was checked with `uv run xarch where`. Run it again before creating each file.

| File | Kind | Why here |
|---|---|---|
| `tests/modules/runstore/recordings.py` | support | Shared by both tests. It imports only the standard library and `unlit.modules.runstore.domain.*`, which both the unit tier (`adapters/`) and the integration tier may import |
| `tests/modules/runstore/adapters/test_recording_loads.py` | test, unit tier | "an adapter's translation": the store's adapters, given events, answer with these reads. The existing adapter tests there use real SQLite in `tmp_path` (`test_db_status_reader.py`) |
| `tests/modules/runstore/application/test_recording_reads.py` | test, integration tier | Drives the real controller over `tests/fakes/` readers, as `tests/modules/runstore/application/test_status.py` does |
| `docs/project/engine-test-map/outside_proof.md` | doc | The map page with `Not proved` |
| `docs/project/engine-test-map/README.md` | doc | One row for the new page |

Nothing under `tests/scenario/`, `unlit/`, `architecture/` or `tests/fakes/` changes. If a fake reader cannot hold a
recorded view, the task stops and says so (see B5). It does not change the fake.

`tests/scenario/masking.py` and `tests/scenario/recording.py` may not be imported, because module tests import test
code only from `tests/modules/runstore/`. The support file re-implements the few masks it needs, narrowly (B2).

## Behaviour

### B1. Which recordings are driven, and the `Not proved` list

A **driven read** is one of these command entries, taken from a recording at the top of `tests/scenario/recordings/`
(not `seams/`):

- format 2: `runs[i].reads.status`, `runs[i].reads.events`, each entry of `runs[i].reads.logs`, and `listing`;
- format 1: `reads.status`, `reads.runs`, `reads.events`, each entry of `reads.logs`.

A read is driven only when all of these hold:

- (a) its `exit_code` is 0;
- (b) its recording holds at least one run;
- (c) the `gseq` of the recording's events, across all its runs, is exactly `1..N` with no repeat;
- (d) for `status`, `control.lease` is `null`; for `runs`, no entry has a non-null `lease`.

Condition (d) is needed because the lease row is not an event. The lease's heartbeat and pid are masked as
`<heartbeat>` and `<pid:N>`, and whether the lease is live depends on the host and the clock at recording time.

The support file holds `NOT_PROVED: dict[str, str]`, which maps a recording's stem, or `<stem>/<read>` for a single
read, to the reason. Each read whose `exit_code` is 0 is in exactly one of two places: it is driven, or it is listed in `NOT_PROVED`
(itself or its whole recording). A read of `logs` is named by its position: `<stem>/logs/<i>`, `i` its index in the
recording's `logs` list; the other reads by `<stem>/<run n>/<read>` (`<stem>/listing` for the listing). A read whose
`exit_code` is not 0 (condition (a); about 55 `logs` reads exit 3, in `one_card_run` and the `wiring_*` recordings)
is a refusal. It is not driven, needs no `NOT_PROVED` entry, and `L0` excludes it by that rule; the map gives it one
class line (B7/B8), since `tests/acceptance/test_logs.py` proves the refusals. A completeness check proves this (test `L0`). A recording file added later
therefore fails the gate until it is classified.

Expected `NOT_PROVED` entries, to be confirmed against the files by `L0`:

| Recording (or read) | Reason |
|---|---|
| `board_two_blockers_refused`, `contract_am`, `multi_repo_dir_refused`, `story_blocked_refused` | no run was recorded: the run was refused, or the scenario ran no run; there are no events to load |
| `feed_replaced_larger`, `feed_replaced_smaller` | the store was replaced during the scenario, so `gseq` repeats across runs (three runs of 14 events: `1..14`, `1..14`, `15..28`, in some order); one store cannot hold both |
| `contract_reset` | a reset gave a later run `gseq` values that overlap an earlier run's (`51..133` beside `87..130`), so condition (c) fails; one store cannot hold both |
| each read whose status or listing shows a lease (about four runs; the exact list comes from condition (d)) | the lease row is not an event; its heartbeat, pid and liveness were the recording host's at recording time |

These classes are not driven by this card and are listed in the map's `Not proved` section (B7), not in
`NOT_PROVED`, because they are not reads in the sense above:

- every `commands[]` entry, because it was run mid-scenario against a store whose state at that moment the final
  events do not pin down; its argument and refusal variants are proved per command by
  `tests/acceptance/test_{status,runs,events,logs}.py`;
- `streams` (`watch --follow`) and `watch` commands, which belong to `watch` and are not among the card's four
  reads;
- the write-side commands (`run`, `resume`, `pause`, `cancel`, `reset`), which belong to milestone 5 (design §7
  l. 175);
- `store_busy_exit_3`'s exit 3, which comes from a held write lock, not from events;
- `contract_backup`, which is proved by card 03.2.5.7;
- each run's `final_status`, `board` and `git`, which are not read-command output (`board` and `git` belong to
  milestone 5).

### B2. Undoing and redoing the masks (`tests/modules/runstore/recordings.py`)

A recording holds placeholders, not values. The support file builds one **substitution** per recording. The
substitution is a two-way map that sends each placeholder string found anywhere in the recording to one concrete
value, and sends that value back.

| Placeholder | Concrete value (the planner picks the exact shape; these rules are fixed) |
|---|---|
| `<time:N:FORM>` | a fixed base instant (UTC, whole seconds, no microseconds) plus `N` seconds, rendered in `FORM` (`iso-z`, `iso-offset`, `iso-naive`, `space-z`, `space-offset`, `space-naive`, as `masking.py` `_form` names them). A higher `N` is a later instant |
| `<run:N>` | a run id unique per `N`, of the shape `am` makes (`YYYYMMDDTHHMMSSZ-xxxxxxxx`) |
| `<uuid:N>` / `<uuid8:N>` | a UUID unique per `N`; `<uuid8:N>` is its first 8 characters |
| `<hex32:N>` | 32 lowercase hex characters unique per `N` |
| `<sha:N>` | 40 hex characters unique per `N` |
| `<pid:N>` | an integer unique per `N`. The recording turns the integer `pid` into a string; the value is put back as an `int` where the key is `pid`, as `masking.py` `_field` takes it out |
| `<tmp>` | the test's `tmp_path`, as a string |
| `<host>`, `<duration>`, `<heartbeat>`, `<scratch>` | a fixed value each |

Rules:

- Concrete values never collide with each other, and never appear in the recording by chance. Redoing the mask is
  an exact reverse lookup of the strings the substitution made, longest first. It is not a re-ranking.
- `as_unlit(value)` changes `am-key:` to `unlit-key:`, `AM_X` to `UNLIT_X`, and the word `am` to `unlit`, in every
  string and key. It uses the same patterns as `masking.py` l. 331-352, written again here. It is applied only to the
  **expected** side, since the recording holds `am`'s text. Any further rename has to be justified by design §5
  l. 112-116 and listed under `Findings` (B7).
- Printing uses the same rule as the CLI: `json.loads(json.dumps(value, sort_keys=True, default=str))`
  (`terminal.py:50-51`). A `Path` or `datetime` therefore compares as its `str()`.
- The support file reads recordings with `Path(__file__)`-relative paths and `json.loads`. It never uses
  `resolve`, `cwd` or `environ`, which unit-tier tests may not use (`xarch where`).

### B3. The recorded view (`tests/modules/runstore/recordings.py`)

From a driven read's envelope `data`, with the mask undone, the support file builds the domain read that the
controller turns into that `data`:

| Read | Recorded view | Built from |
|---|---|---|
| `status` | a `StatusRead` (`domain/status_read.py`). `tree`: the recorded `run`'s fields except `story_id`, plus `stories` whole, plus `config: {"story_id", "isolation_warning"}` from `run.story_id` and `warnings` (`[]` gives `None`, `[w]` gives `w`). `as_of_seq` and `store_id` as recorded. No lease, `live=False`, no claims, no requests. `events`: `EventCheck("compared", mismatches=…)` from `integrity` when `checked` is true; otherwise the state whose reason `integrity_view` prints (an unchecked integrity with any other reason is in `NOT_PROVED`) | `status_payload` (`application/logic/status.py:71-88`) |
| `runs` | a `RunsRead` (`domain/runs_read.py`): one `RunsEntry` per recorded entry, its `RunSummary` validated from the entry without `lease`, `lease=None`. `as_of_seq` and `store_id` as recorded | `runs_payload` (`logic/runs.py`) |
| `events` | an `EventsRead` (`domain/events_read.py`): one `EventRow` per recorded line. `seq` is `gseq`, `run_seq` is the line's `seq`, `kind` is `event`, and `payload`, `ts`, `story`, `card`, `phase` and `attempt` are as recorded. `head` as recorded | `events_payload` (`logic/events.py:45-53`) |
| `logs` | the run tree the logs reader returns (`DbLogsReader.run_tree`, a `dict`) restricted to what the selection reads, and the artifact texts `{path: text}` of each `present` artifact | `logs` logic (`logic/logs.py`) |

The view is how the controller's input is described, not a second copy of its logic. Where the view needs a field the
printed `data` does not hold, the field is taken from the store's read in test `L1`'s row and named in the support
file. It is never invented.

### B4. Load (unit tier, `tests/modules/runstore/adapters/test_recording_loads.py`)

For each driven recording, the test works in `tmp_path` as follows:

1. Create `runs.db` with `RunsDatabase.open_db()` (`adapters/runs_database.py:69`). Create each distinct `repo_dir`
   named by a `run_upsert` payload as a real folder under `tmp_path` (`<tmp>/sandbox/project` and the others).
2. Register each repo folder once with `DbProjects.register(repo_dir, now)`, using a fixed `now`.
3. Insert every event of every run in ascending `gseq` with `DbEvents.insert(project_id=…, run_id, ts, kind=event,
   payload, source=…, story_id, card_id, phase, attempt, run_seq=seq)` (`adapters/db_events.py:26`). The events
   come from `reads.events.envelope.data.events`. Afterwards each row's global `seq` equals the recorded `gseq`, and
   the test asserts this.
4. For each run, rebuild its projection with `DbRunStore.rebuild_from_events(run_id)`
   (`adapters/db_run_store.py:521`), on a store opened with `DbRunStore.open(…, repo_dir=<the run's repo_dir>,
   run_id=<the run>, clock=<a fixed clock>, now=<fixed>)` (l. 156). `force` stays `False`, because a fresh projection
   has nothing to diverge from. The store is closed before any read. After the load, no `leases` row exists for a
   loaded run. If closing leaves a lease row, the task stops and reports it.

Only public adapter methods are used. `_insert_event` and every other private name are off limits.

Then each driven read's question is asked of the reader the wiring uses (`bootstrap/app.py:251-345`), assembled as
`tests/modules/runstore/adapters/test_db_status_reader.py` assembles it:

| Read | Question |
|---|---|
| `status <run> --repo-dir R` | `DbStatusReader.read(run, R, is_live=lambda lease: False)` |
| `runs --repo-dir R` / `--all-projects` | `DbRunsReader.read(...)` with the same scope |
| `events <run>` (the recordings' `events` reads carry no `--repo-dir` and no option) | `DbEventsReader.read_run(run, None, None, None, None)` |
| `logs <run> <card> [--phase P] [--attempt N] --repo-dir R` | `DbLogsReader.run_tree(run, R)` (the card, phase and attempt only choose what the view keeps) |

The arguments come from the read's `argv`, with the mask undone. An option the support file does not know raises
`ValueError` naming it, so it is never silently dropped.

**L1, the assertion.** The store's read, printed (B2) and with the mask redone, equals the recorded view, printed and
with the mask redone:

- `status`: every key of the view's `tree` equals the store's tree at that key, with `stories` compared whole.
  `as_of_seq` is equal. `events` is `compared` with the recorded mismatches, in order. `lease` is `None`. `store_id`
  is a 32-hex string, and the store's real value is entered in the substitution as the recorded `<hex32:N>` before
  the mask is redone.
- `runs`: the entries are compared in order, each summary dumped whole, with `lease=None`. `as_of_seq` and
  `store_id` are treated as for `status`.
- `events`: every row's journal line and `seq` are compared, and so is `head`.
- `logs`: the view's tree restriction equals the store's tree at those keys.

### B5. Print (integration tier, `tests/modules/runstore/application/test_recording_reads.py`)

For each driven read, the real controller is built with `tests/modules/runstore/application/helpers.py`
`controller(...)`, given the following:

- `FakeStatusReader`, `FakeRunsReader`, `FakeEventsReader` or `FakeLogsReader`, each holding the recorded view (B3);
- `FakeRepoFolders`, mapping every repo folder string in the read's `argv` to itself;
- `FakeClock(NOW)` and `FakeProcesses(HERE, {})`. No lease is shown, so neither the clock nor a pid decides
  anything;
- for `logs`, `FakeAttemptFiles` holding the recorded artifact texts at their paths.

When: the contract command parsed from the read's `argv` (`ShowStatus`, `ListRuns`, `ShowEvents` or `ShowLogs`, from
`unlit.modules.runstore.contract`).

Then: the result is the `…Shown` variant. Its `data`, printed (B2) and with the mask redone, equals
`as_unlit(envelope["data"])` of the recording.

The test is one Given/When/Then table, with one row per driven read and `id="<scenario>/<run n>/<read>"`. The
integration tier asks for a row per `Result` variant; here every row is the `Shown` variant, since the refusals are
proved by the existing `test_{status,runs,events,logs}.py` of this folder. If a fake reader's constructor cannot hold a
recorded view, the task stops and says so, because `tests/fakes/` is not changed by this card.

### B6. The envelope and the exit code

For each driven read, test `P1` also asserts that the recording's `envelope["ok"]` is `true` and its `exit_code` is
`0`, which is what a `…Shown` result becomes in `engine_show`. The `{"ok": false, …}` side and exit codes 1 and 3 are
not exercised here (B1).

### B7. What a difference means

A comparison that fails falls under one of three cases:

- **A frozen naming decision** (design §5 l. 112-116), for example a path whose folder is named after the program.
  It is handled by a named, narrow rename on the expected side in the support file, and recorded under `Findings` in
  `outside_proof.md` with the recording and the field.
- **A difference only the recording's circumstances explain** (host, clock, a file `am` read that is not an event).
  The read moves to `NOT_PROVED` with that reason and is recorded under `Not proved`.
- **Anything else.** This is a behaviour of `runstore` that differs from `am`. The task stops and reports it, naming
  the recording, the read, the field and the two values. The comparison is never loosened to pass. Fixing `runstore`
  is in scope only when the fix restores `am`'s behaviour in code this milestone brought over; otherwise it is a
  finding for the maintainer.

### B8. The map page (`docs/project/engine-test-map/outside_proof.md`)

The card names no `am` test file, so the page has no `am` test rows. It holds:

- `Source:` this card (`f2717cab`), the recordings of milestone 0, and design §7 l. 172.
- `## Findings`: every rename from B7, and every behaviour difference that was reported, or `None.`
- `## Proved`: one row per driven read, with columns `recording | run | read | load row (L1 id) | print row (P1 id)`.
- `## Not proved`: one row per `NOT_PROVED` entry, with columns `recording | read | reason`, followed by the class
  lines of B1.

`README.md` gains one row for the page under `## Milestone 2: the files mapped`, in that table's columns, with
`Tests` as `—`. Its counts are given in the note (driven reads, not-proved reads).

## Tests

Tiers come from the folder (`docs/project/testing.md`).

| Id | File | Tier | Why this tier | Proves |
|---|---|---|---|---|
| `L0` | `adapters/test_recording_loads.py` | unit | A rule about the test data, checked by reading the recordings folder; it needs no port | Every read of every recording (B1) is either driven or in `NOT_PROVED`, never both. Every `NOT_PROVED` key names an existing recording, or a read that exists |
| `L1` | `adapters/test_recording_loads.py` | unit | An adapter's translation: the real store adapters over real SQLite in `tmp_path`, as the existing adapter tests do; no port | The store, given a recording's events, answers each driven read with the recorded view (B4). One row per driven read, `id="<scenario>/<run n>/<read>"` |
| `L2` | `adapters/test_recording_loads.py` | unit | As `L1` | After the load, each event's global `seq` equals its recorded `gseq`, and no loaded run has a lease row (B4 steps 3-4). One row per driven recording |
| `S1` | `adapters/test_recording_loads.py` | unit | A pure rule of the support file; it lives beside its first user, since support files have no tier of their own | Undoing then redoing the masks gives the recording back unchanged, for every driven recording (the substitution is a bijection on the strings it touches). `as_unlit` renames `am-key:`, `AM_X` and the word `am`, and leaves `amber`, `game` and `AM` without a following capital alone (a table of strings) |
| `P1` | `application/test_recording_reads.py` | integration | Drives the real controller over fakes and asserts the `Result` | The controller, given the recorded view, prints `as_unlit` of what `am` printed, and the envelope is `ok`/0 (B5, B6). One row per driven read, the same ids as `L1` |

No test asserts wall-clock time. Every instant comes from the substitution or from a fixed `now`/clock. No test is
skipped or xfailed, and none reaches a private name.

Runtime: the gate runs about 6409 tests in about 60s. `L1` and `L2` open one SQLite file per recording, which is
about 65 files and a few thousand inserts. If the two files together add more than about 20s, the planner shares one
loaded store per recording between its reads, through a module-level cache keyed by scenario. The cache must not be
a pytest fixture with a wider scope than the tier allows.

## Out of scope

- `watch` and its streams. The write commands and their recordings (milestone 5, design §7 l. 175). `board` and
  `git` changes.
- Mid-scenario `commands[]` replays, which belong to milestone 5's full replay (design §12 l. 272).
- Changing any product code, `tests/fakes/`, `tests/scenario/`, the profile or a guard. The only exception is a fix
  that B7 allows.
- The sibling cards of story S6 and any `am` test-file map.

## Calls flagged for the maintainer

1. **The split proof.** No tier both loads through the store and runs the controller (table above). The proof is
   two tests chained through the recorded view, rather than one test. Proving the whole envelope through the real
   wiring with a loaded store would need either the acceptance tier to import `runstore` adapters, or a seeding entry
   in `bootstrap/`. Both are profile or product changes, and both are the maintainer's call.
2. **Final reads only.** `commands[]` entries are not replayed (B1). Milestone 5 replays every recording.
3. **Runs with a lease are `Not proved`.** A later card could write the lease row through `DbLeases` and give the
   controller a clock and processes that reproduce the recorded liveness.

## Hand-off to the planner

- Suggested tasks:
  - (1) The support file with the substitution, `as_unlit`, printing and `NOT_PROVED`, with tests `S1` and `L0`.
  - (2) The load (`L1`, `L2`).
  - (3) The print (`P1`).
  - (4) The map page and the README row.

  Tasks 1-3 each leave the gates green. `NOT_PROVED` is filled in task 1 from conditions (a)-(d), then finished by
  B7's outcomes in tasks 2-3.
- Run `uv run xarch where` on every new path first. `xarch check --strict` must stay clean. The support file imports
  only stdlib and `runstore/domain`.
- Read before writing: `tests/scenario/README.md` l. 102-137 and 196-272; `tests/scenario/masking.py` (do not import
  it); `tests/modules/runstore/adapters/test_db_status_reader.py` (store assembly);
  `tests/modules/runstore/application/helpers.py` and `test_status.py` (controller over fakes); `bootstrap/app.py`
  l. 251-345 (which readers the wiring uses).

### Review focus candidates

- A placeholder that appears both inside a payload and inside a printed path (`<run:N>` within a `prompt_path`):
  redoing the mask must give the same placeholder in both places.
- A `<time:N:…>` that appears in two forms. The two concrete strings differ, but both must map back to the same `N`.
- An `events` read whose `--since`/`--kind` style option is unknown to the support file: it must raise, not compare
  the full list.
- A multi-project recording (`--all-projects` listing): each run's `project_id` must come from its own `repo_dir`.
- A recording whose `integrity` is `checked: false`: the view must give the matching `EventCheck` state, or the read
  must be listed, never compared as `compared`.
