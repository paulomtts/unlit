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

---

# 03.2.6.1 runstore: the outside proof from the recordings Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prove, for every recording read that can be driven, that `unlit`'s store loaded with the recording's events answers `status`, `runs`, `events` and `logs` with what `am` printed, and list every read that cannot be driven with its reason.

**Architecture:** One support file, `tests/modules/runstore/recordings.py` (stdlib plus `runstore/domain` only), reads the frozen recordings, classifies their reads, undoes and redoes the masks, and builds the *recorded view* (the domain read the controller prints from). A unit-tier test loads each recording's events through `DbEvents.insert` and `DbRunStore.rebuild_from_events` and holds the real readers to the recorded view (`L1`, `L2`, plus `S1`/`L0` for the support file). An integration-tier test drives the real `RunstoreController` over `tests/fakes/` readers holding the recorded view and holds its printed `data` to `as_unlit` of what `am` printed (`P1`). A map page lists every proved and not-proved read.

**Tech Stack:** Python 3.13, pytest, SQLite (real, in `tmp_path`), pydantic domain models, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/03-2-6-1-runstore-the-f2717cab.md` (prepended above; the executor reads both).

## Global Constraints

- No product code changes: nothing under `unlit/`, `tests/scenario/`, `tests/fakes/`, `architecture/`, and no change to `tests/architecture/test_rules.py`.
- The recordings `tests/scenario/recordings/*.json` are read, never edited; `seams/` is not read.
- `tests/scenario/masking.py` and `tests/scenario/recording.py` are never imported; module tests import test code only from `tests/modules/runstore/`.
- `tests/modules/runstore/recordings.py` imports only the standard library and `unlit.modules.runstore.domain.*`, and never uses `resolve`, `cwd`, `absolute`, `expanduser`, `os.environ` or `os.getenv`.
- No `#` comments anywhere; docstrings state contracts only.
- No test is skipped or xfailed; no test asserts wall-clock time; no private name (`_x`) is imported from another file.
- A table test's body has no `if`, `match`, `try`, `for` or `while` statement and no `if` expression; every row is a `pytest.param(..., id=...)`.
- `as_unlit` renames only `am-key:` → `unlit-key:`, `AM_X` → `UNLIT_X` and the word `am` → `unlit`, on the expected side only.
- Printing is `json.loads(json.dumps(value, sort_keys=True, default=str))`.
- Gates, green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Stop a long run with `timeout` (for example `timeout 900 uv run pytest -q`), never with `pkill`/`killall`.
- Commits end with the line `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## What the prototype found, and where the plan departs from the spec

The planner built every file of this plan against the real recordings before writing it down; the code below is that code, and the counts are measured, not estimated. Four outcomes differ from the spec's expectations. Each is allowed by the spec (B1 "to be confirmed against the files by `L0`", B7 second case), and each is recorded under `Findings` on the map page:

1. **`contract_reset` is driven.** Its runs' `gseq` interleave (`51..133` beside `87..130`) but together are exactly `1..133`, so condition (c) holds; only its `3/status` (a control request, item 2) is not proved.
2. **Three more blocker classes, all "the recording's circumstances" (B7):**
   - `REQUEST`: a status whose `control.requests` is not empty (10 reads). Like the lease, a `run_controls` row is not an event, so a store rebuilt from events holds none.
   - `EARLY`: a `status`, `runs` or `events` read whose `as_of_seq`/`head` is below the recording's event count (34 reads, the `feed_*` family). It was made before the scenario's last event; the card proves end-of-scenario reads.
   - `LANES`: a listing of two or more runs in a lane-form recording (10 reads). Lane times are unranked (`<lane-time:FORM>`), so the newest-first order cannot be rebuilt. Without this rule 6 such listings fail `L1` and 4 pass only because the tie-break happens to agree.
3. **One B7 difference, listed as `STORY_ORDER`:** `resume_killed_milestone/1/status`. `am`'s projection, written live across a resume, lists story `<uuid:5>` before `<uuid:4>`; the events (and any projection rebuilt from them) give `<uuid:4>` first. No `runstore` code can restore `am`'s order from events, so it is not a fix this card may make; it is a finding for the maintainer.
4. **Shapes the spec left open:** the `logs` view's tree is the `stories` of the same run's recorded `status` read (the only key `LogsService` reads), so a `logs` read is driven only when its run's status read is (`UNDRIVEN_STATUS`; none today). `EventRow` fields no recording holds (`project_id`, `schema`, `source`) are named in `NOT_PRINTED` and never compared. `<lane-time:FORM>` is undone to one fixed instant. A placeholder the spec's table does not name (`<board:N>`, `<seconds>`, `<day>`, ...) is left as text on both sides.

Measured: 436 reads; 46 refusals (all `logs`, exit 3); 390 answered; **309 driven** (82 `status`, 50 `runs`, 97 `events`, 80 `logs`) across 64 recordings; **81 not proved** through 69 `NOT_PROVED` entries. `L1`+`L2`+`S1`+`L0` run in about 16 s and `P1` in about 4 s, so no load cache is needed (spec threshold: 20 s). The full gate went from 6409 to 7167 tests, about 80 s.

## Review Focus

1. **A placeholder standing alone and inside a longer string** (`<run:1>` as `run_id` and inside a `prompt_path`): undoing must give one concrete value in both places and redoing must give the same placeholder back. Pinned by `test_a_substitution_undoes_and_redoes_each_placeholder[a run id alone and inside a path is one value]` (Task 1).
2. **One `<time:N:…>` in two forms** (`iso-z` in an event's payload, `space-offset` in the status `started_at`): two concrete strings, one instant, each redone to its own form. Pinned by `...[one time in two forms is one instant written twice]` (Task 1), and by every `L1` status row, where the store reparses the payload's `iso-z` and prints `space-offset`.
3. **An option the support file does not know** (`events --since`, `logs --follow`, a stray argument): `question` must raise `ValueError` naming it, never compare the full list. Pinned by `test_a_question_with_an_option_it_does_not_know_is_refused` (Task 2).
4. **A multi-project recording**: each run's project id must come from its own `repo_dir`, registered in the order of first event. Pinned by the `L1` rows `contract_runs/listing` and `contract_status/2/status` (`--repo-dir <tmp>/sandbox/second`), which compare `project.id` and `project.repo_dir` (Task 2).
5. **A recording whose `integrity` is `checked: false`** (none is driven today): the view must give the matching `EventCheck` state, never `compared`. Pinned by `test_the_recorded_view_of_a_status_has_the_event_check_its_integrity_names` (Task 2); an unknown reason raises `KeyError` from `UNCHECKED`.

---

### Task 1: The support file's masks, classification and `NOT_PROVED` (tests `S1`, `L0`)

**Files:**
- Create: `tests/modules/runstore/recordings.py`
- Create: `tests/modules/runstore/adapters/test_recording_loads.py`

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces (in `tests.modules.runstore.recordings`):
  - constants `RECORDINGS: Path`, `BASE: datetime`, `HOST`, `HEARTBEAT`, `SCRATCH: str`, `DURATION: float`, `PID_BASE: int`, `PLACEHOLDER`, `PID`, `HEX32: re.Pattern[str]`, the reasons `NO_RUN`, `REPLACED`, `LEASE`, `REQUEST`, `EARLY`, `LANES`, `UNDRIVEN_STATUS`, `STORY_ORDER: str`, `BLOCKERS`, `FINDINGS: tuple[str, ...]`, `NOT_PROVED: dict[str, str]`;
  - `class Substitution(undo: dict[str, str], redo: dict[str, str], pattern: re.Pattern[str])` with `Substitution.of(body: object, tmp: Path) -> Substitution`, `.bound(placeholder: str, value: str) -> Substitution`, `.undone(value: object) -> object`, `.redone(value: object) -> object`;
  - `printed(value: object) -> object`, `as_unlit(value: object) -> object`;
  - `class Read(scenario: str, key: str, run: str | None, command: str, entry: dict[str, Any])` with properties `id -> str` (`"<scenario>/<key>"`) and `data -> dict[str, Any]`;
  - `scenarios() -> list[str]`, `recording(scenario: str) -> dict[str, Any]`, `runs_of(scenario: str) -> list[dict[str, Any]]`, `reads(scenario: str) -> tuple[Read, ...]`, `answered(scenario: str) -> list[Read]`, `events_of(scenario: str) -> list[dict[str, Any]]`, `head_of(scenario: str) -> int`, `status_of(read: Read) -> Read | None`, `not_proved(read: Read) -> str | None`, `blockers(read: Read) -> list[str]`, `driven_reads() -> list[Read]`, `driven_scenarios() -> list[str]`.

- [ ] **Step 1: Check the placement of both new files**

Run:
```bash
uv run xarch where tests/modules/runstore/recordings.py
uv run xarch where tests/modules/runstore/adapters/test_recording_loads.py
```
Expected: the first says `kind: support`; the second says `kind: test, unit tier`, `mirrors: adapters/ in module 'runstore'`, and `test code: from tests/modules/runstore/ only`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runstore/adapters/test_recording_loads.py` with exactly:

```python
import json
from pathlib import Path

import pytest

from tests.modules.runstore import recordings
from tests.modules.runstore.recordings import FINDINGS, NOT_PROVED, PLACEHOLDER, Substitution, as_unlit

TMP = Path("/recorded/tmp")
"""What `<tmp>` stands for where no file is written."""


@pytest.mark.parametrize("scenario", [pytest.param(scenario, id=scenario) for scenario in recordings.driven_scenarios()])
def test_undoing_then_redoing_the_masks_gives_the_recording_back(scenario: str) -> None:
    body = recordings.recording(scenario)
    substitution = Substitution.of(body, TMP)
    undone = substitution.undone(body)
    assert (PLACEHOLDER.findall(json.dumps(undone)), substitution.redone(undone)) == ([], body)


@pytest.mark.parametrize("value, renamed", [
    pytest.param("am-key:abc", "unlit-key:abc", id="the key prefix am-key: becomes unlit-key:"),
    pytest.param("AM_HOME=1", "UNLIT_HOME=1", id="AM_ before a capital becomes UNLIT_"),
    pytest.param("run am status", "run unlit status", id="the word am becomes unlit"),
    pytest.param("amber game", "amber game", id="am inside a longer word stays"),
    pytest.param("AM and AM_x", "AM and AM_x", id="AM alone or before a small letter stays"),
    pytest.param("agent-manager am_x x-am", "agent-manager am_x x-am", id="am joined by _ or - stays"),
    pytest.param({"am": ["am"]}, {"unlit": ["unlit"]}, id="keys and nested strings are renamed too"),
    pytest.param({"n": 3, "ok": None}, {"n": 3, "ok": None}, id="a value that is no string stays"),
])
def test_as_unlit(value: object, renamed: object) -> None:
    assert as_unlit(value) == renamed


def test_every_answered_read_with_a_blocker_is_not_proved_for_one_of_its_blockers() -> None:
    misfiled = [
        (read.id, recordings.not_proved(read), recordings.blockers(read))
        for scenario in recordings.scenarios()
        for read in recordings.answered(scenario)
        if recordings.blockers(read) and recordings.not_proved(read) not in recordings.blockers(read)
    ]
    assert misfiled == []


def test_a_not_proved_read_with_no_blocker_is_not_proved_for_a_finding() -> None:
    unexplained = [
        (read.id, recordings.not_proved(read))
        for scenario in recordings.scenarios()
        for read in recordings.answered(scenario)
        if not recordings.blockers(read) and recordings.not_proved(read) is not None
        and recordings.not_proved(read) not in FINDINGS
    ]
    assert unexplained == []


def test_every_not_proved_key_names_a_recording_or_an_answered_read() -> None:
    known = {*recordings.scenarios(), *(read.id for scenario in recordings.scenarios() for read in recordings.answered(scenario))}
    assert sorted(set(NOT_PROVED) - known) == []


@pytest.mark.parametrize("value, undone", [
    pytest.param(
        {"run_id": "<run:1>", "prompt_path": "<tmp>/runs/<run:1>/p.txt"},
        {"run_id": "20260101T000000Z-d0000001", "prompt_path": "/recorded/tmp/runs/20260101T000000Z-d0000001/p.txt"},
        id="a run id alone and inside a path is one value",
    ),
    pytest.param(
        ["<time:2:iso-z>", "<time:2:space-offset>", "<lane-time:iso-offset>"],
        ["2026-01-01T00:00:02Z", "2026-01-01 00:00:02+00:00", "2026-01-01T00:00:00+00:00"],
        id="one time in two forms is one instant written twice",
    ),
    pytest.param(
        {"pid": "<pid:3>", "detail": "pid <pid:3> died", "duration": "<duration>"},
        {"pid": 900003, "detail": "pid 900003 died", "duration": 1.5},
        id="a pid field is an int and a duration field a number",
    ),
    pytest.param(
        ["<uuid:4>", "branch-<uuid8:4>", "<hex32:1>", "<sha:2>"],
        ["a0000004-0000-4000-8000-000000000004", "branch-a0000004", "b" + "0" * 30 + "1", "c" + "0" * 38 + "2"],
        id="a short uuid is the first 8 characters of its uuid",
    ),
    pytest.param(
        "<board:1> resets <day> <seconds>", "<board:1> resets <day> <seconds>", id="a placeholder it does not name stays",
    ),
])
def test_a_substitution_undoes_and_redoes_each_placeholder(value: object, undone: object) -> None:
    substitution = Substitution.of(value, TMP)
    assert (substitution.undone(value), substitution.redone(undone)) == (undone, value)
```

- [ ] **Step 3: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_recording_loads.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'tests.modules.runstore.recordings'`.

- [ ] **Step 4: Write the support file**

Create `tests/modules/runstore/recordings.py` with exactly:

```python
"""The recordings of milestone 0 as the outside proof reads them: which reads are driven, the masks undone and redone,
`am`'s name changed to `unlit`, and the recorded view each driven read is printed from.

A recording is read from `tests/scenario/recordings/` and never written. A placeholder `PLACEHOLDER` does not name (a
board stem, a backup stamp, a usage-limit clock, ...) is left as the text it is, on both sides of every comparison.
"""

import functools
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

RECORDINGS = Path(__file__).parents[2] / "scenario" / "recordings"
"""The folder of the recordings; `seams/` below it is not read."""

BASE = datetime(2026, 1, 1, tzinfo=UTC)
"""The instant `<time:N:FORM>` counts its `N` seconds from; every `<lane-time:FORM>` is this instant itself."""

HOST = "recorded-host"
"""What `<host>` stands for."""

HEARTBEAT = "2025-06-01T00:00:00+00:00"
"""What `<heartbeat>` stands for."""

SCRATCH = "Scr4tchX"
"""What `<scratch>` stands for."""

DURATION = 1.5
"""What `<duration>` stands for, as the value of a field named `duration`."""

PID_BASE = 900000
"""`<pid:N>` stands for `PID_BASE + N`: an `int` as the value of a field named `pid`, its digits anywhere else."""

PLACEHOLDER = re.compile(
    r"<(?:run|uuid|uuid8|hex32|sha|pid):\d+>"
    r"|<time:\d+:(?:iso|space)-(?:z|offset|naive)>"
    r"|<lane-time:(?:iso|space)-(?:z|offset|naive)>"
    r"|<tmp>|<host>|<heartbeat>|<scratch>"
)
"""Every placeholder a `Substitution` undoes inside a string; `<duration>` is undone only as a field's value."""

PID = re.compile(r"<pid:\d+>")
HEX32 = re.compile(r"[0-9a-f]{32}")
KEY_PREFIX = re.compile(r"(?<![A-Za-z0-9_-])am-key:")
VARIABLE_PREFIX = re.compile(r"(?<![A-Za-z0-9_])AM_(?=[A-Z])")
PROGRAM = re.compile(r"(?<![A-Za-z0-9_-])am(?![A-Za-z0-9_-])")

NO_RUN = "no run was recorded: the run was refused, or the scenario ran no run; there are no events to load"
REPLACED = "the store was replaced during the scenario, so gseq repeats across runs; one store cannot hold both"
LEASE = "the lease row is not an event; its heartbeat, pid and liveness were the recording host's at recording time"
REQUEST = "the control request row is not an event; a store rebuilt from the events holds none"
EARLY = "read before the scenario's last event: a store holding every event answers with a later head"
LANES = "the lane form leaves every time unranked, so the newest-first order of the listing's runs cannot be rebuilt"
UNDRIVEN_STATUS = "its run's status read, which its view is built from, is not driven"
BLOCKERS = (NO_RUN, REPLACED, LEASE, REQUEST, EARLY, LANES, UNDRIVEN_STATUS)
"""Every reason `blockers` gives, each read from the recording alone."""

STORY_ORDER = (
    "am's projection, written live across the resume, lists story <uuid:5> before <uuid:4>; the events give them in the"
    " order of their first event, <uuid:4> first, and a projection rebuilt from them keeps that order (Findings)"
)
FINDINGS = (STORY_ORDER,)
"""Every reason a read with no blocker is not driven: a difference test `L1` found (spec B7), each recorded under
`Findings` in `docs/project/engine-test-map/outside_proof.md`."""

NOT_PROVED: dict[str, str] = {
    "board_escalated_blocks_dependent/listing": LANES,
    "board_one_slot/listing": LANES,
    "board_two_blockers_refused": NO_RUN,
    "board_two_independent/listing": LANES,
    "contract_am": NO_RUN,
    "contract_cancel/2/status": LEASE,
    "contract_cancel/3/status": REQUEST,
    "contract_cancel/4/status": REQUEST,
    "contract_cancel/listing": LEASE,
    "contract_pause/2/status": LEASE,
    "contract_pause/listing": LEASE,
    "contract_reset/3/status": REQUEST,
    "contract_resume/2/status": REQUEST,
    "contract_resume/3/status": LEASE,
    "contract_resume/listing": LEASE,
    "detached_board_pause_resume/1/status": REQUEST,
    "detached_board_pause_resume/listing": LANES,
    "detached_milestone_pause_resume/1/status": REQUEST,
    "feed_cursor_above_head/1/status": EARLY,
    "feed_cursor_above_head/1/events": EARLY,
    "feed_cursor_above_head/2/status": EARLY,
    "feed_cursor_above_head/2/events": EARLY,
    "feed_cursor_above_head/3/status": EARLY,
    "feed_cursor_above_head/3/events": EARLY,
    "feed_cursor_at_head/1/status": EARLY,
    "feed_cursor_at_head/1/events": EARLY,
    "feed_cursor_at_head/2/status": EARLY,
    "feed_cursor_at_head/2/events": EARLY,
    "feed_cursor_at_head/3/status": EARLY,
    "feed_cursor_at_head/3/events": EARLY,
    "feed_from_now/1/status": EARLY,
    "feed_from_now/1/events": EARLY,
    "feed_from_now/2/status": EARLY,
    "feed_from_now/2/events": EARLY,
    "feed_from_now/3/status": EARLY,
    "feed_from_now/3/events": EARLY,
    "feed_from_now/4/status": EARLY,
    "feed_from_now/4/events": EARLY,
    "feed_replaced_larger": REPLACED,
    "feed_replaced_smaller": REPLACED,
    "feed_since_seq_resume/1/status": EARLY,
    "feed_since_seq_resume/1/events": EARLY,
    "feed_since_seq_resume/2/status": EARLY,
    "feed_since_seq_resume/2/events": EARLY,
    "feed_since_seq_resume/3/status": EARLY,
    "feed_since_seq_resume/3/events": EARLY,
    "feed_since_seq_resume/4/status": EARLY,
    "feed_since_seq_resume/4/events": EARLY,
    "feed_since_seq_resume/5/status": EARLY,
    "feed_since_seq_resume/5/events": EARLY,
    "feed_since_seq_resume/6/status": EARLY,
    "feed_since_seq_resume/6/events": EARLY,
    "feed_snapshot_race/1/status": EARLY,
    "feed_snapshot_race/1/events": EARLY,
    "live_cancel_relaunch/1/status": REQUEST,
    "live_cancel_relaunch/listing": LANES,
    "live_pause_resume/1/status": REQUEST,
    "live_reset_relaunch/1/status": REQUEST,
    "live_reset_relaunch/listing": LANES,
    "milestone_parked_continues/listing": LANES,
    "multi_repo_dir_refused": NO_RUN,
    "multi_two_prefixes/listing": LANES,
    "parallel_relaunch_after_escalation/listing": LANES,
    "resume_killed_milestone/1/status": STORY_ORDER,
    "store_busy_exit_3/1/status": LEASE,
    "store_busy_exit_3/listing": LEASE,
    "store_two_processes_in_order/listing": LANES,
    "story_blocked_refused": NO_RUN,
    "story_detached_pause_resume/1/status": REQUEST,
}
"""Each recording (by stem) or read (by `Read.id`) that is not driven, with the reason."""


def _time(number: int, form: str) -> str:
    instant = BASE + timedelta(seconds=number)
    separator = "T" if form.startswith("iso-") else " "
    zone = {"z": "Z", "offset": "+00:00", "naive": ""}[form.split("-", 1)[1]]
    return instant.strftime(f"%Y-%m-%d{separator}%H:%M:%S") + zone


def _concrete(placeholder: str, tmp: str) -> str:
    kind, _, rest = placeholder[1:-1].partition(":")
    fixed = {"tmp": tmp, "host": HOST, "heartbeat": HEARTBEAT, "scratch": SCRATCH}
    if kind in fixed:
        return fixed[kind]
    if kind == "lane-time":
        return _time(0, rest)
    if kind == "time":
        number, _, form = rest.partition(":")
        return _time(int(number), form)
    number = int(rest)
    return {
        "run": f"20260101T000000Z-d{number:07x}",
        "uuid": f"a{number:07x}-0000-4000-8000-{number:012x}",
        "uuid8": f"a{number:07x}",
        "hex32": f"b{number:031x}",
        "sha": f"c{number:039x}",
        "pid": str(PID_BASE + number),
    }[kind]


def _strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for key, item in value.items() for text in (key, *_strings(item))]
    if isinstance(value, list):
        return [text for item in value for text in _strings(item)]
    return []


def _alternation(redo: dict[str, str]) -> re.Pattern[str]:
    return re.compile("|".join(re.escape(value) for value in sorted(redo, key=len, reverse=True)) or "(?!)")


@dataclass(frozen=True)
class Substitution:
    """A two-way map between the placeholders found in one recording and the concrete values they stand for.

    `undo` sends each placeholder to its value; `redo` sends each value back to its placeholder, and `pattern` matches
    every value of `redo`, longest first. Values never collide, so redoing is an exact reverse lookup.
    """

    undo: dict[str, str]
    redo: dict[str, str]
    pattern: re.Pattern[str]

    @classmethod
    def of(cls, body: object, tmp: Path) -> "Substitution":
        """The substitution of every placeholder found anywhere in `body`, keys included, `<tmp>` standing for `tmp`.
        Two placeholders given one value raise `ValueError`."""
        found = sorted({match for text in _strings(body) for match in PLACEHOLDER.findall(text)})
        undo = {placeholder: _concrete(placeholder, str(tmp)) for placeholder in found}
        redo = {value: placeholder for placeholder, value in undo.items()}
        if len(redo) != len(undo):
            raise ValueError("two placeholders of one recording were given the same value")
        return cls(undo, redo, _alternation(redo))

    def bound(self, placeholder: str, value: str) -> "Substitution":
        """This substitution with `value` also redone as `placeholder`: a value the store made, such as its store id."""
        redo = {**self.redo, value: placeholder}
        return Substitution(self.undo, redo, _alternation(redo))

    def undone(self, value: object) -> object:
        """`value` with every placeholder replaced by its value, keys included; `<pid:N>` as the value of a key `pid`
        becomes an `int`, and `<duration>` as the value of a key `duration` becomes `DURATION`."""
        if isinstance(value, str):
            return PLACEHOLDER.sub(lambda found: self.undo[found.group(0)], value)
        if isinstance(value, list):
            return [self.undone(item) for item in value]
        if isinstance(value, dict):
            return {self.undone(key): self._undone_field(key, item) for key, item in value.items()}
        return value

    def redone(self, value: object) -> object:
        """`value` with every value this substitution made replaced by its placeholder, keys included: the reverse of
        `undone`."""
        if isinstance(value, str):
            return self.pattern.sub(lambda found: self.redo[found.group(0)], value)
        if isinstance(value, list):
            return [self.redone(item) for item in value]
        if isinstance(value, dict):
            return {self.redone(key): self._redone_field(key, item) for key, item in value.items()}
        return value

    def _undone_field(self, key: str, item: object) -> object:
        if key == "pid" and isinstance(item, str) and PID.fullmatch(item):
            return int(self.undo[item])
        if key == "duration" and item == "<duration>":
            return DURATION
        return self.undone(item)

    def _redone_field(self, key: str, item: object) -> object:
        if key == "pid" and type(item) is int and str(item) in self.redo:
            return self.redo[str(item)]
        if key == "duration" and item == DURATION:
            return "<duration>"
        return self.redone(item)


def printed(value: object) -> object:
    """`value` as the CLI prints it: `json.dumps` with sorted keys and `str` for any other object, read back."""
    return json.loads(json.dumps(value, sort_keys=True, default=str))


def _renamed(text: str) -> str:
    text = KEY_PREFIX.sub("unlit-key:", text)
    text = VARIABLE_PREFIX.sub("UNLIT_", text)
    return PROGRAM.sub("unlit", text)


def as_unlit(value: object) -> object:
    """`value` with the program renamed in every string and key: `am-key:` to `unlit-key:`, `AM_` before a capital
    to `UNLIT_`, and the word `am` (not part of a longer word or of a name joined by `_` or `-`) to `unlit`."""
    if isinstance(value, str):
        return _renamed(value)
    if isinstance(value, list):
        return [as_unlit(item) for item in value]
    if isinstance(value, dict):
        return {_renamed(key): as_unlit(item) for key, item in value.items()}
    return value


@dataclass(frozen=True)
class Read:
    """One read command of a recording: `key` names it in the recording (`<run n>/status`, `<run n>/events`, `runs`,
    `logs/<i>`, `listing`), `run` is its run's placeholder id (`None` for `runs` and `listing`), `command` its first
    word (`listing` is a `runs`), and `entry` the command entry as recorded."""

    scenario: str
    key: str
    run: str | None
    command: str
    entry: dict[str, Any]

    @property
    def id(self) -> str:
        """`<scenario>/<key>`: the read's row id in tests `L1` and `P1`, and its key in `NOT_PROVED`."""
        return f"{self.scenario}/{self.key}"

    @property
    def data(self) -> dict[str, Any]:
        """The `data` of the recorded envelope."""
        return self.entry["envelope"]["data"]


def scenarios() -> list[str]:
    """The stem of every recording at the top of the recordings folder, sorted."""
    return sorted(path.stem for path in RECORDINGS.glob("*.json"))


@functools.cache
def recording(scenario: str) -> dict[str, Any]:
    """The recording `scenario`, as stored."""
    return json.loads((RECORDINGS / f"{scenario}.json").read_text(encoding="utf-8"))


def runs_of(scenario: str) -> list[dict[str, Any]]:
    """The recording's runs, each with its `run` id, `events` and `reads`: format 1's one run, or format 2's `runs`."""
    body = recording(scenario)
    if body["format"] == 1:
        return [{"run": body["reads"]["events"]["argv"][1], "events": body["events"], "reads": body["reads"]}]
    return body["runs"]


@functools.cache
def reads(scenario: str) -> tuple[Read, ...]:
    """Every read of the recording: per run its `status` and `events`; format 1's `runs`; every `logs` entry by its
    position across the runs; format 2's `listing`. A read recorded as `null` is not one."""
    body = recording(scenario)
    found: list[Read] = []
    logs: list[tuple[str, dict[str, Any]]] = []
    for number, run in enumerate(runs_of(scenario), start=1):
        found += [
            Read(scenario, f"{number}/{command}", run["run"], command, run["reads"][command])
            for command in ("status", "events")
            if run["reads"].get(command) is not None
        ]
        logs += [(run["run"], entry) for entry in run["reads"].get("logs", [])]
    if body["format"] == 1:
        found.append(Read(scenario, "runs", None, "runs", body["reads"]["runs"]))
    found += [Read(scenario, f"logs/{index}", run, "logs", entry) for index, (run, entry) in enumerate(logs)]
    if body.get("listing") is not None:
        found.append(Read(scenario, "listing", None, "runs", body["listing"]))
    return tuple(found)


def answered(scenario: str) -> list[Read]:
    """The reads of `scenario` whose `exit_code` is 0; any other is a refusal, never driven and never listed."""
    return [read for read in reads(scenario) if read.entry["exit_code"] == 0]


def events_of(scenario: str) -> list[dict[str, Any]]:
    """Every event of every run, each as its run's `events` read printed it, ascending by `gseq`."""
    lines = [line for run in runs_of(scenario) for line in run["reads"]["events"]["envelope"]["data"]["events"]]
    return sorted(lines, key=lambda line: line["gseq"])


def head_of(scenario: str) -> int:
    """How many events the recording's runs hold: the head of a store that holds them all."""
    return sum(len(run["events"]) for run in runs_of(scenario))


def status_of(read: Read) -> Read | None:
    """The `status` read of `read`'s run; `None` when there is none."""
    return next((other for other in reads(read.scenario) if other.command == "status" and other.run == read.run), None)


def not_proved(read: Read) -> str | None:
    """Why `read` is not driven: its own `NOT_PROVED` entry, else its recording's, else `None`."""
    return NOT_PROVED.get(read.id, NOT_PROVED.get(read.scenario))


def blockers(read: Read) -> list[str]:
    """Each reason of `BLOCKERS` that keeps `read`, whose `exit_code` is 0, from being driven; empty when none does."""
    runs = runs_of(read.scenario)
    gseqs = sorted(event["gseq"] for run in runs for event in run["events"])
    data = read.data
    seen = data.get("as_of_seq", data.get("head"))
    status = status_of(read) if read.command == "logs" else None
    lanes = recording(read.scenario).get("observed", {}).get("order") == "lanes"
    found = [
        (NO_RUN, not runs),
        (REPLACED, gseqs != list(range(1, len(gseqs) + 1))),
        (LEASE, read.command == "status" and data["control"]["lease"] is not None),
        (LEASE, read.command == "runs" and any(entry["lease"] is not None for entry in data["runs"])),
        (REQUEST, read.command == "status" and bool(data["control"]["requests"])),
        (EARLY, read.command != "logs" and seen != head_of(read.scenario)),
        (LANES, read.command == "runs" and lanes and len(data["runs"]) > 1),
        (
            UNDRIVEN_STATUS,
            read.command == "logs"
            and (status is None or status.entry["exit_code"] != 0 or not_proved(status) is not None or bool(blockers(status))),
        ),
    ]
    return list(dict.fromkeys(reason for reason, holds in found if holds))


def driven_reads() -> list[Read]:
    """Every driven read of every recording: `exit_code` 0, and neither it nor its recording in `NOT_PROVED`."""
    return [read for scenario in scenarios() for read in answered(scenario) if not_proved(read) is None]


def driven_scenarios() -> list[str]:
    """Every recording with at least one driven read, sorted."""
    return list(dict.fromkeys(read.scenario for read in driven_reads()))
```

The `NOT_PROVED` entries were generated from `blockers` over the recordings: a recording whose every answered read has `NO_RUN` or `REPLACED` gets one entry under its stem; every other read with a blocker gets one entry under its id with its first blocker; `resume_killed_milestone/1/status` is the one `STORY_ORDER` entry (found by `L1` in Task 2, recorded here so every task leaves the gate green).

- [ ] **Step 5: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_recording_loads.py`
Expected: PASS, `80 passed` (64 `S1` round trips, 8 `as_unlit` rows, 5 substitution rows, 3 `L0` tests).

If an `L0` test fails, its assertion lists the reads concerned: a read with a blocker that is not listed (add its entry with its first blocker), or a key that names nothing. Never delete a recording's read to make it pass.

- [ ] **Step 6: Run the gates**

Run:
```bash
uv run ruff check
timeout 600 uv run xarch check --strict
timeout 900 uv run pytest -q
```
Expected: `All checks passed!`; `OK: no violations` with no `strict:` finding; all tests pass.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runstore/recordings.py tests/modules/runstore/adapters/test_recording_loads.py
git commit -m "runstore: the recordings' masks, driven reads and NOT_PROVED for the outside proof (f2717cab)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: The recorded view and the load (tests `L1`, `L2`)

**Files:**
- Modify: `tests/modules/runstore/recordings.py` (imports at the top; append the question and the views at the end)
- Modify: `tests/modules/runstore/adapters/test_recording_loads.py` (replace the whole file)

**Interfaces:**
- Consumes (Task 1): `Substitution`, `printed`, `as_unlit`, `Read`, `recording`, `runs_of`, `events_of`, `status_of`, `driven_reads`, `driven_scenarios`, `HEX32`, `PLACEHOLDER`, `FINDINGS`, `NOT_PROVED`.
- Consumes (product, unchanged): `DbEvents.insert(*, project_id, run_id, ts, kind, payload, source, story_id, card_id, phase, attempt, run_seq) -> EventRow` (`unlit/modules/runstore/adapters/db_events.py:26`); `DbProjects.register(repo_dir, now) -> int`; `DbRunStore.open(client, database, projects, leases, events, rows, checkpoints, outbox, queries, replay, clock, retry, repo_dir, run_id, now)` and `.rebuild_from_events(run_id)` (`db_run_store.py:156`, `:521`); `DbStatusReader.read(run_id, project, is_live) -> StatusRead`; `DbRunsReader.read(project, limit, before, is_live) -> RunsRead`; `DbEventsReader.read_run(run_id, after_seq, limit, tail, before_seq) -> EventsRead`; `DbLogsReader.run_tree(run_id, root) -> dict | None`; `DbLeases.read_leases() -> list[LeaseRow]`.
- Produces (in `tests.modules.runstore.recordings`, used by Task 3):
  - `class Question(command: str, run: str | None, card: str | None, repo_dir: Path | None, all_projects: bool, phase: str | None, attempt: int | None)`, `OPTIONS`, `ARGUMENTS`, `question(argv: list[str]) -> Question`;
  - `NOT_PRINTED: dict[str, object]`, `UNCHECKED: dict[str, str]`, `ATTEMPT_PATHS: tuple[str, ...]`;
  - `status_view(data: dict[str, Any]) -> StatusRead`, `runs_view(data: dict[str, Any]) -> RunsRead`, `events_view(data: dict[str, Any]) -> EventsRead`;
  - `class LogsView(tree: dict[str, Any], texts: dict[Path, str], steps: dict[tuple[str, str, str], dict[int, Path]])`, `logs_view(status: dict[str, Any], data: dict[str, Any]) -> LogsView`.

- [ ] **Step 1: Write the failing tests**

Replace the whole of `tests/modules/runstore/adapters/test_recording_loads.py` with exactly:

```python
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.modules.runstore import recordings
from tests.modules.runstore.recordings import FINDINGS, HEX32, NOT_PROVED, PLACEHOLDER, Read, Substitution, as_unlit, printed
from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.sql.client import Migration, SqliteClient
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_events_reader import DbEventsReader
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_logs_reader import DbLogsReader
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.db_runs_reader import DbRunsReader
from unlit.modules.runstore.adapters.db_status_reader import DbStatusReader
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import SCHEMA, SCHEMA_VERSION, RunsDatabase
from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.status_read import EventCheck

TMP = Path("/recorded/tmp")
"""What `<tmp>` stands for where no file is written."""

NOW = datetime(2026, 6, 1, tzinfo=UTC)
"""The fixed instant every project row is registered at and every store's clock reads; no read prints it."""


class _Clock:
    """A clock that always reads `NOW`."""

    def now(self) -> datetime:
        return NOW


def _never_live(lease: LeaseRow) -> bool:
    return False


def _db(root: Path) -> Path:
    return root / "data" / "runs.db"


def _client(root: Path) -> SqliteClient:
    return SqliteClient(_db(root), (Migration(SCHEMA_VERSION, SCHEMA),))


def _repo_dirs(scenario: str, substitution: Substitution) -> dict[str, Path]:
    """Each run's `repo_dir` as its first `run_upsert` names it, masks undone, keyed by the run's id, masks undone, in
    the order of the runs' first `run_upsert`."""
    found: dict[str, Path] = {}
    for line in recordings.events_of(scenario):
        if line["event"] == "run_upsert":
            found.setdefault(substitution.undone(line["run_id"]), Path(substitution.undone(line["payload"]["repo_dir"])))
    return found


def _load(scenario: str, root: Path, substitution: Substitution) -> list[EventRow]:
    """Load every event of `scenario` into a fresh `runs.db` under `root` through `DbEvents.insert`, in `gseq` order,
    each repo folder created and registered when its first event comes; then rebuild every run's projection through
    `DbRunStore.rebuild_from_events`, each store closed before the next. The rows as inserted."""
    repos = _repo_dirs(scenario, substitution)
    RunsDatabase(_db(root), RandomIds()).open_db().close()
    client = _client(root)
    events, projects = DbEvents(client), DbProjects(client, LocalFiles())
    project_ids: dict[Path, int] = {}
    inserted: list[EventRow] = []
    try:
        with client.connect() as connection:
            for line in recordings.events_of(scenario):
                event = substitution.undone(line)
                repo = repos[event["run_id"]]
                if repo not in project_ids:
                    repo.mkdir(parents=True, exist_ok=True)
                    project_ids[repo] = projects.register(repo, NOW)
                inserted.append(
                    events.insert(
                        project_id=project_ids[repo],
                        run_id=event["run_id"],
                        ts=event["ts"],
                        kind=event["event"],
                        payload=event["payload"],
                        source="live",
                        story_id=event["story"],
                        card_id=event["card"],
                        phase=event["phase"],
                        attempt=event["attempt"],
                        run_seq=event["seq"],
                    )
                )
            connection.commit()
    finally:
        client.close()
    for run_id, repo in repos.items():
        store = _open_store(root, repo, run_id)
        try:
            store.rebuild_from_events(run_id)
        finally:
            store.close()
    return inserted


def _open_store(root: Path, repo: Path, run_id: str) -> DbRunStore:
    client = _client(root)
    return DbRunStore.open(
        client, RunsDatabase(_db(root), RandomIds()), DbProjects(client, LocalFiles()), DbLeases(client), DbEvents(client),
        DbRunRows(client), DbCheckpoints(client), DbOutbox(client), RunQueries(client), RunReplay(), _Clock(), BusyRetry(),
        repo, run_id, NOW,
    )


def _leases(root: Path) -> list[LeaseRow]:
    client = _client(root)
    try:
        return DbLeases(client).read_leases()
    finally:
        client.close()


def _parts(root: Path) -> tuple[RunsDatabase, RunQueries, DbEvents, DbLeases, DbProjects]:
    client = _client(root)
    return RunsDatabase(_db(root), RandomIds()), RunQueries(client), DbEvents(client), DbLeases(client), DbProjects(client, LocalFiles())


def _status(read: Read, root: Path, substitution: Substitution) -> tuple[object, object]:
    asked = recordings.question(substitution.undone(read.entry["argv"]))
    database, queries, events, leases, projects = _parts(root)
    found = DbStatusReader(database, queries, events, leases, projects, RunReplay()).read(asked.run, asked.repo_dir, _never_live)
    view = recordings.status_view(substitution.undone(read.data))
    masks = substitution.bound(read.data["store_id"], found.store_id)
    tree = {key: found.tree[key] for key in view.tree if key != "config"}
    tree["config"] = {key: found.tree["config"][key] for key in view.tree["config"]}
    got = (found.as_of_seq, bool(HEX32.fullmatch(found.store_id)), found.store_id, tree, found.events, found.lease)
    want = (view.as_of_seq, True, view.store_id, view.tree, view.events, None)
    return masks.redone(printed(got)), substitution.redone(printed(want))


def _runs(read: Read, root: Path, substitution: Substitution) -> tuple[object, object]:
    asked = recordings.question(substitution.undone(read.entry["argv"]))
    database, queries, events, leases, projects = _parts(root)
    scope = None if asked.all_projects else asked.repo_dir
    found = DbRunsReader(database, queries, events, leases, projects).read(scope, None, None, _never_live)
    view = recordings.runs_view(substitution.undone(read.data))
    masks = substitution.bound(read.data["store_id"], found.store_id)
    entries = [(entry.summary.model_dump(), entry.lease) for entry in found.entries]
    got = (found.as_of_seq, bool(HEX32.fullmatch(found.store_id)), found.store_id, entries)
    want = (view.as_of_seq, True, view.store_id, [(entry.summary.model_dump(), None) for entry in view.entries])
    return masks.redone(printed(got)), substitution.redone(printed(want))


def _events(read: Read, root: Path, substitution: Substitution) -> tuple[object, object]:
    asked = recordings.question(substitution.undone(read.entry["argv"]))
    database, queries, events, _, projects = _parts(root)
    found = DbEventsReader(database, queries, events, projects).read_run(asked.run, None, None, None, None)
    view = recordings.events_view(substitution.undone(read.data))
    got = (found.head, [(row.seq, row.journal_line()) for row in found.rows])
    want = (view.head, [(row.seq, row.journal_line()) for row in view.rows])
    return substitution.redone(printed(got)), substitution.redone(printed(want))


def _logs(read: Read, root: Path, substitution: Substitution) -> tuple[object, object]:
    asked = recordings.question(substitution.undone(read.entry["argv"]))
    database, queries, _, _, projects = _parts(root)
    found = DbLogsReader(database, queries, projects).run_tree(asked.run, asked.repo_dir)
    view = recordings.logs_view(substitution.undone(recordings.status_of(read).data), substitution.undone(read.data))
    got = None if found is None else {key: found[key] for key in view.tree}
    return substitution.redone(printed(got)), substitution.redone(printed(view.tree))


_COMPARED = {"status": _status, "runs": _runs, "events": _events, "logs": _logs}
"""For each read command: the store's answer and the recorded view, each printed with the masks redone."""


@pytest.mark.parametrize("scenario", [pytest.param(scenario, id=scenario) for scenario in recordings.driven_scenarios()])
def test_undoing_then_redoing_the_masks_gives_the_recording_back(scenario: str) -> None:
    body = recordings.recording(scenario)
    substitution = Substitution.of(body, TMP)
    undone = substitution.undone(body)
    assert (PLACEHOLDER.findall(json.dumps(undone)), substitution.redone(undone)) == ([], body)


@pytest.mark.parametrize("value, renamed", [
    pytest.param("am-key:abc", "unlit-key:abc", id="the key prefix am-key: becomes unlit-key:"),
    pytest.param("AM_HOME=1", "UNLIT_HOME=1", id="AM_ before a capital becomes UNLIT_"),
    pytest.param("run am status", "run unlit status", id="the word am becomes unlit"),
    pytest.param("amber game", "amber game", id="am inside a longer word stays"),
    pytest.param("AM and AM_x", "AM and AM_x", id="AM alone or before a small letter stays"),
    pytest.param("agent-manager am_x x-am", "agent-manager am_x x-am", id="am joined by _ or - stays"),
    pytest.param({"am": ["am"]}, {"unlit": ["unlit"]}, id="keys and nested strings are renamed too"),
    pytest.param({"n": 3, "ok": None}, {"n": 3, "ok": None}, id="a value that is no string stays"),
])
def test_as_unlit(value: object, renamed: object) -> None:
    assert as_unlit(value) == renamed


def test_every_answered_read_with_a_blocker_is_not_proved_for_one_of_its_blockers() -> None:
    misfiled = [
        (read.id, recordings.not_proved(read), recordings.blockers(read))
        for scenario in recordings.scenarios()
        for read in recordings.answered(scenario)
        if recordings.blockers(read) and recordings.not_proved(read) not in recordings.blockers(read)
    ]
    assert misfiled == []


def test_a_not_proved_read_with_no_blocker_is_not_proved_for_a_finding() -> None:
    unexplained = [
        (read.id, recordings.not_proved(read))
        for scenario in recordings.scenarios()
        for read in recordings.answered(scenario)
        if not recordings.blockers(read) and recordings.not_proved(read) is not None
        and recordings.not_proved(read) not in FINDINGS
    ]
    assert unexplained == []


def test_every_not_proved_key_names_a_recording_or_an_answered_read() -> None:
    known = {*recordings.scenarios(), *(read.id for scenario in recordings.scenarios() for read in recordings.answered(scenario))}
    assert sorted(set(NOT_PROVED) - known) == []


@pytest.mark.parametrize("value, undone", [
    pytest.param(
        {"run_id": "<run:1>", "prompt_path": "<tmp>/runs/<run:1>/p.txt"},
        {"run_id": "20260101T000000Z-d0000001", "prompt_path": "/recorded/tmp/runs/20260101T000000Z-d0000001/p.txt"},
        id="a run id alone and inside a path is one value",
    ),
    pytest.param(
        ["<time:2:iso-z>", "<time:2:space-offset>", "<lane-time:iso-offset>"],
        ["2026-01-01T00:00:02Z", "2026-01-01 00:00:02+00:00", "2026-01-01T00:00:00+00:00"],
        id="one time in two forms is one instant written twice",
    ),
    pytest.param(
        {"pid": "<pid:3>", "detail": "pid <pid:3> died", "duration": "<duration>"},
        {"pid": 900003, "detail": "pid 900003 died", "duration": 1.5},
        id="a pid field is an int and a duration field a number",
    ),
    pytest.param(
        ["<uuid:4>", "branch-<uuid8:4>", "<hex32:1>", "<sha:2>"],
        ["a0000004-0000-4000-8000-000000000004", "branch-a0000004", "b" + "0" * 30 + "1", "c" + "0" * 38 + "2"],
        id="a short uuid is the first 8 characters of its uuid",
    ),
    pytest.param(
        "<board:1> resets <day> <seconds>", "<board:1> resets <day> <seconds>", id="a placeholder it does not name stays",
    ),
])
def test_a_substitution_undoes_and_redoes_each_placeholder(value: object, undone: object) -> None:
    substitution = Substitution.of(value, TMP)
    assert (substitution.undone(value), substitution.redone(undone)) == (undone, value)


@pytest.mark.parametrize("argv, message", [
    pytest.param(["events", "r", "--since", "3"], "unknown option '--since'", id="an events option it does not know"),
    pytest.param(["logs", "r", "c", "--follow", "--repo-dir", "/x"], "unknown option '--follow'", id="logs --follow"),
    pytest.param(["status", "r", "s", "--repo-dir", "/x"], "unexpected argument 's'", id="one argument too many"),
])
def test_a_question_with_an_option_it_does_not_know_is_refused(argv: list[str], message: str) -> None:
    with pytest.raises(ValueError, match=re.escape(message)):
        recordings.question(argv)


@pytest.mark.parametrize("integrity, check", [
    pytest.param(
        {"checked": True, "reason": None, "mismatches": []}, EventCheck("compared"), id="a checked integrity was compared",
    ),
    pytest.param(
        {"checked": True, "reason": None, "mismatches": [
            {"node": {"story": None, "card": None, "phase": None, "attempt": None}, "field": "status",
             "journal": "started", "projection": "done", "kind": "stale"},
        ]},
        EventCheck("compared", mismatches=(Mismatch({"story": None, "card": None, "phase": None, "attempt": None},
                                                    "status", "started", "done", "stale"),)),
        id="its mismatches are kept in order",
    ),
    pytest.param({"checked": False, "reason": "no events", "mismatches": []}, EventCheck("no_events"), id="no events"),
    pytest.param({"checked": False, "reason": "lease is live", "mismatches": []}, EventCheck("live"), id="a live lease"),
    pytest.param(
        {"checked": False, "reason": "events unreadable: bad line", "mismatches": []},
        EventCheck("unreadable", error="bad line"),
        id="unreadable events keep their error",
    ),
])
def test_the_recorded_view_of_a_status_has_the_event_check_its_integrity_names(integrity: dict, check: EventCheck) -> None:
    data = {
        "run": {"id": "r", "workflow": "task", "repo_dir": "/x", "base_branch": "main", "branch_prefix": "c1",
                "status": "done", "started_at": None, "story_id": None},
        "stories": [], "warnings": [], "integrity": integrity, "as_of_seq": 1, "store_id": None,
    }
    assert recordings.status_view(data).events == check


@pytest.mark.parametrize("read", [pytest.param(read, id=read.id) for read in recordings.driven_reads()])
def test_a_recordings_events_load_into_the_recorded_view(read: Read, tmp_path: Path) -> None:
    substitution = Substitution.of(recordings.recording(read.scenario), tmp_path)
    _load(read.scenario, tmp_path, substitution)
    got, want = _COMPARED[read.command](read, tmp_path, substitution)
    assert got == want


@pytest.mark.parametrize("scenario", [pytest.param(scenario, id=scenario) for scenario in recordings.driven_scenarios()])
def test_a_loaded_recording_keeps_every_gseq_and_leaves_no_lease(scenario: str, tmp_path: Path) -> None:
    inserted = _load(scenario, tmp_path, Substitution.of(recordings.recording(scenario), tmp_path))
    runs = recordings.runs_of(scenario)
    read_back = [sorted(line["gseq"] for line in run["reads"]["events"]["envelope"]["data"]["events"]) for run in runs]
    recorded = [sorted(event["gseq"] for event in run["events"]) for run in runs]
    got = ([row.seq for row in inserted], read_back, _leases(tmp_path))
    assert got == ([line["gseq"] for line in recordings.events_of(scenario)], recorded, [])
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_recording_loads.py`
Expected: FAIL, `317 failed, 144 passed`: the 3 question rows and the 309 `L1` rows with `AttributeError: module 'tests.modules.runstore.recordings' has no attribute 'question'`, the 5 integrity rows with `... has no attribute 'status_view'`; the Task 1 tests and the 64 `L2` rows pass, since the load needs nothing new.

- [ ] **Step 3: Add the domain imports to the support file**

In `tests/modules/runstore/recordings.py`, replace the line

```python
from typing import Any
```

with

```python
from typing import Any

from unlit.modules.runstore.domain.event_row import EventRow
from unlit.modules.runstore.domain.events_read import EventsRead
from unlit.modules.runstore.domain.mismatch import Mismatch
from unlit.modules.runstore.domain.run_summary import RunSummary
from unlit.modules.runstore.domain.runs_read import RunsEntry, RunsRead
from unlit.modules.runstore.domain.status_read import EventCheck, StatusRead
```

- [ ] **Step 4: Append the question and the views to the support file**

Append exactly this to the end of `tests/modules/runstore/recordings.py` (it starts with two blank lines after `driven_scenarios`):

```python


@dataclass(frozen=True)
class Question:
    """What a read asked, from its `argv` with the masks undone."""

    command: str
    run: str | None
    card: str | None
    repo_dir: Path | None
    all_projects: bool
    phase: str | None
    attempt: int | None


OPTIONS = {"--repo-dir": 1, "--phase": 1, "--attempt": 1, "--all-projects": 0}
"""Each option a recorded read passes, with the number of values it takes."""

ARGUMENTS = {"status": 1, "runs": 0, "events": 1, "logs": 2}
"""The most positional arguments each read command takes."""


def question(argv: list[str]) -> Question:
    """The question `argv` asks: `status [RUN] --repo-dir R`, `runs --repo-dir R` or `runs --all-projects`, `events
    RUN`, `logs RUN CARD --repo-dir R [--phase P] [--attempt N]`. An option outside `OPTIONS`, or one argument too many,
    raises `ValueError` naming it, so nothing is dropped."""
    command, *rest = argv
    options: dict[str, str | None] = {}
    positional: list[str] = []
    index = 0
    while index < len(rest):
        word = rest[index]
        if word.startswith("--") and word not in OPTIONS:
            raise ValueError(f"unknown option {word!r} in {argv!r}")
        if word in OPTIONS:
            options[word] = rest[index + 1] if OPTIONS[word] else None
            index += 1 + OPTIONS[word]
        else:
            positional.append(word)
            index += 1
    if len(positional) > ARGUMENTS[command]:
        raise ValueError(f"unexpected argument {positional[ARGUMENTS[command]]!r} in {argv!r}")
    repo, attempt = options.get("--repo-dir"), options.get("--attempt")
    return Question(
        command=command,
        run=positional[0] if positional and command != "runs" else None,
        card=positional[1] if command == "logs" else None,
        repo_dir=None if repo is None else Path(repo),
        all_projects="--all-projects" in options,
        phase=options.get("--phase"),
        attempt=None if attempt is None else int(attempt),
    )


NOT_PRINTED = {"project_id": 0, "schema": 1, "source": "live"}
"""The fields of an `EventRow` that `events` never prints, so no recording holds them: the recorded view sets them to
these values, and neither test `L1` nor `P1` compares them."""


def status_view(data: dict[str, Any]) -> StatusRead:
    """The `StatusRead` that `status_payload` prints `data` (masks undone) from: the run's tree as `status` reads it (the
    run's fields but `story_id`, `stories`, and a `config` of `story_id` and `isolation_warning`), no lease, no claim,
    no request, and the event check `integrity` names."""
    run = data["run"]
    warnings = data["warnings"]
    if len(warnings) > 1:
        raise ValueError(f"a status shows one warning at most, got {warnings!r}")
    tree = {key: value for key, value in run.items() if key != "story_id"}
    tree["stories"] = data["stories"]
    tree["config"] = {"story_id": run["story_id"], "isolation_warning": warnings[0] if warnings else None}
    return StatusRead(
        as_of_seq=data["as_of_seq"], store_id=data["store_id"], run_id=run["id"], tree=tree, events=_check(data["integrity"])
    )


UNCHECKED = {"lease is live": "live", "no events": "no_events"}
"""The `EventCheck` state of each reason an unchecked `integrity` gives, but `events unreadable: ...`."""


def _check(integrity: dict[str, Any]) -> EventCheck:
    if integrity["checked"]:
        return EventCheck("compared", mismatches=tuple(Mismatch(**mismatch) for mismatch in integrity["mismatches"]))
    reason = integrity["reason"]
    if reason.startswith("events unreadable: "):
        return EventCheck("unreadable", error=reason.removeprefix("events unreadable: "))
    return EventCheck(UNCHECKED[reason])


def runs_view(data: dict[str, Any]) -> RunsRead:
    """The `RunsRead` that `runs_payload` prints `data` (masks undone) from: each entry's summary without its `lease`,
    and no lease row."""
    entries = tuple(
        RunsEntry(RunSummary.model_validate({key: value for key, value in entry.items() if key != "lease"}), None, False)
        for entry in data["runs"]
    )
    return RunsRead(as_of_seq=data["as_of_seq"], store_id=data["store_id"], entries=entries)


def events_view(data: dict[str, Any]) -> EventsRead:
    """The `EventsRead` that `events_payload` prints `data` (masks undone) from: one row per line, its `seq` the line's
    `gseq` and its `run_seq` the line's `seq`, and the fields no line holds set to `NOT_PRINTED`."""
    rows = tuple(
        EventRow(
            seq=line["gseq"],
            run_id=line["run_id"],
            run_seq=line["seq"],
            ts=line["ts"],
            kind=line["event"],
            story_id=line["story"],
            card_id=line["card"],
            phase=line["phase"],
            attempt=line["attempt"],
            payload=line["payload"],
            **NOT_PRINTED,
        )
        for line in data["events"]
    )
    return EventsRead(head=data["head"], rows=rows)


ATTEMPT_PATHS = ("prompt_path", "result_path", "stdout_path")
"""The attempt fields `logs` reads as paths."""


@dataclass(frozen=True)
class LogsView:
    """What `logs` prints from: the run's `tree` as far as `logs` reads it (only `stories`, as the run's status read
    printed them, each attempt's `ATTEMPT_PATHS` as `Path`s), the `texts` of the present artifacts by path, and for a
    deterministic phase the `steps`, `{(run, card, phase): {n: folder}}`."""

    tree: dict[str, Any]
    texts: dict[Path, str]
    steps: dict[tuple[str, str, str], dict[int, Path]]


def logs_view(status: dict[str, Any], data: dict[str, Any]) -> LogsView:
    """The `LogsView` of the `logs` `data` (masks undone) whose run's status read printed `status` (masks undone). The
    read is of a deterministic phase when it shows no status and no prompt path: its attempt's folder is then the folder
    of its `stdout` artifact."""
    stories = [
        {
            **story,
            "subtasks": [
                {
                    **subtask,
                    "phases": [
                        {**phase, "attempts": [_with_paths(attempt) for attempt in phase["attempts"]]}
                        for phase in subtask["phases"]
                    ],
                }
                for subtask in story["subtasks"]
            ],
        }
        for story in status["stories"]
    ]
    artifacts = data["artifacts"]
    texts = {Path(item["path"]): item["text"] for item in artifacts.values() if item["present"]}
    deterministic = data["status"] is None and artifacts["prompt"]["path"] is None
    steps = (
        {(data["run_id"], data["card"], data["phase"]): {data["attempt"]: Path(artifacts["stdout"]["path"]).parent}}
        if deterministic
        else {}
    )
    return LogsView(tree={"stories": stories}, texts=texts, steps=steps)


def _with_paths(attempt: dict[str, Any]) -> dict[str, Any]:
    return {key: Path(value) if key in ATTEMPT_PATHS and value is not None else value for key, value in attempt.items()}
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_recording_loads.py`
Expected: PASS, `461 passed` (80 from Task 1, 3 question rows, 5 integrity rows, 309 `L1` rows, 64 `L2` rows), in about 16 s.

If an `L1` row fails, read its diff, redone with placeholders, and decide by spec B7. (a) A frozen naming decision: a named rename on the expected side, recorded under `Findings`. (b) A difference only the recording's circumstances explain: a `NOT_PROVED` entry with a reason constant added to `BLOCKERS` (when the recording alone shows it) or to `FINDINGS` (when only `L1` shows it). (c) Anything else: stop and report the recording, the read, the field and the two values. Never loosen the comparison. With the recordings at this commit, no row fails.

- [ ] **Step 6: Run the gates**

Run:
```bash
uv run ruff check
timeout 600 uv run xarch check --strict
timeout 900 uv run pytest -q
```
Expected: `All checks passed!`; `OK: no violations` with no `strict:` finding; all tests pass.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runstore/recordings.py tests/modules/runstore/adapters/test_recording_loads.py
git commit -m "runstore: the outside proof's load: each recording's events through the store answer with the recorded view (f2717cab)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: The print (test `P1`, and B6)

**Files:**
- Create: `tests/modules/runstore/application/test_recording_reads.py`

**Interfaces:**
- Consumes (Tasks 1-2): `recordings.driven_reads()`, `recordings.recording`, `recordings.question`, `recordings.status_of`, `recordings.status_view`, `recordings.runs_view`, `recordings.events_view`, `recordings.logs_view`, `Question`, `Read`, `Substitution`, `as_unlit`, `printed`.
- Consumes (unchanged): `tests/modules/runstore/application/helpers.py` `controller(reader=, folders=, runs_reader=, events_reader=, logs_reader=, attempt_files=, ...) -> RunstoreController`; `FakeStatusReader(runs, *, as_of_seq, store_id)` with `StoredRun(run_id, project, tree, events=...)`; `FakeRunsReader(runs, *, as_of_seq, store_id)` with `ListedRun(summary, project)`; `FakeEventsReader(read)`; `FakeLogsReader(*trees)`; `FakeAttemptFiles(texts=, steps=)`; `FakeRepoFolders(folders, real)`; the contract's `ShowStatus`, `ListRuns`, `ShowEvents`, `ShowLogs`, `StatusShown`, `RunsShown`, `EventsShown`, `LogsShown`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where tests/modules/runstore/application/test_recording_reads.py`
Expected: `kind: test, integration tier`, `mirrors: application/controller.py in module 'runstore'`, `fakes: may import tests/fakes/`.

- [ ] **Step 2: Write the test**

Create `tests/modules/runstore/application/test_recording_reads.py` with exactly:

```python
"""Use case: each read command prints what `am` printed, given the view `am` printed it from."""
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.fakes.fake_attempt_files import FakeAttemptFiles
from tests.fakes.fake_events_reader import FakeEventsReader
from tests.fakes.fake_logs_reader import FakeLogsReader
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.fakes.fake_runs_reader import FakeRunsReader, ListedRun
from tests.fakes.fake_status_reader import FakeStatusReader, StoredRun
from tests.modules.runstore import recordings
from tests.modules.runstore.application.helpers import controller
from tests.modules.runstore.recordings import Question, Read, Substitution, as_unlit, printed
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    EventsShown,
    ListRuns,
    LogsShown,
    RunsShown,
    ShowEvents,
    ShowLogs,
    ShowStatus,
    StatusShown,
)

TMP = Path("/recorded/tmp")
"""What `<tmp>` stands for: the fakes read no file, so any absolute folder does."""

SHOWN = (StatusShown, RunsShown, EventsShown, LogsShown)
"""The variant each read command returns when it shows its data."""

ASKED: dict[type, Callable[[RunstoreController, object], object]] = {
    ShowStatus: RunstoreController.status,
    ListRuns: RunstoreController.runs,
    ShowEvents: RunstoreController.events,
    ShowLogs: RunstoreController.logs,
}
"""The controller method each command is asked through."""


def _folders(asked: Question) -> FakeRepoFolders:
    repos = {} if asked.repo_dir is None else {asked.repo_dir: asked.repo_dir}
    return FakeRepoFolders(repos, set(repos))


def _status(read: Read, asked: Question, data: dict[str, object], masks: Substitution) -> tuple[dict, object, object]:
    view = recordings.status_view(data)
    reader = FakeStatusReader(
        [StoredRun(view.run_id, asked.repo_dir, view.tree, events=view.events)], as_of_seq=view.as_of_seq, store_id=view.store_id
    )
    return {"reader": reader, "folders": _folders(asked)}, ShowStatus(asked.run, asked.repo_dir), StatusShown(as_unlit(read.data))


def _runs(read: Read, asked: Question, data: dict[str, object], masks: Substitution) -> tuple[dict, object, object]:
    view = recordings.runs_view(data)
    project = None if asked.all_projects else asked.repo_dir
    reader = FakeRunsReader(
        [ListedRun(entry.summary, project) for entry in view.entries], as_of_seq=view.as_of_seq, store_id=view.store_id
    )
    when = ListRuns(asked.repo_dir or Path("."), asked.all_projects, None, None)
    return {"runs_reader": reader, "folders": _folders(asked)}, when, RunsShown(as_unlit(read.data))


def _events(read: Read, asked: Question, data: dict[str, object], masks: Substitution) -> tuple[dict, object, object]:
    given = {"events_reader": FakeEventsReader(recordings.events_view(data)), "folders": _folders(asked)}
    return given, ShowEvents(asked.run, False, None, None, None, None, None), EventsShown(as_unlit(read.data))


def _logs(read: Read, asked: Question, data: dict[str, object], masks: Substitution) -> tuple[dict, object, object]:
    view = recordings.logs_view(masks.undone(recordings.status_of(read).data), data)
    given = {
        "logs_reader": FakeLogsReader(view.tree),
        "attempt_files": FakeAttemptFiles(texts=view.texts, steps=view.steps),
        "folders": _folders(asked),
    }
    when = ShowLogs(asked.run, asked.card, asked.phase, asked.attempt, False, None, asked.repo_dir)
    return given, when, LogsShown(as_unlit(read.data))


_ROWS = {"status": _status, "runs": _runs, "events": _events, "logs": _logs}
"""For each read command: the fakes holding the recorded view, the command its `argv` asks, and the variant holding
`as_unlit` of what `am` printed."""


def _row(read: Read) -> object:
    masks = Substitution.of(recordings.recording(read.scenario), TMP)
    asked = recordings.question(masks.undone(read.entry["argv"]))
    given, when, then = _ROWS[read.command](read, asked, masks.undone(read.data), masks)
    return pytest.param(given, when, then, masks, id=read.id)


def _masked(result: object, masks: Substitution) -> object:
    return type(result)(masks.redone(printed(result.data))) if isinstance(result, SHOWN) else result


@pytest.mark.parametrize("given, when, then, masks", [_row(read) for read in recordings.driven_reads()])
def test_a_driven_read_prints_what_am_printed(given: dict, when: object, then: object, masks: Substitution) -> None:
    assert _masked(ASKED[type(when)](controller(**given), when), masks) == then


def test_every_driven_read_was_printed_ok_with_exit_code_0() -> None:
    printed_otherwise = [
        read.id for read in recordings.driven_reads() if (read.entry["envelope"]["ok"], read.entry["exit_code"]) != (True, 0)
    ]
    assert printed_otherwise == []
```

The table's fourth column, `masks`, carries the row's `Substitution`, since the comparison is made with the masks redone; `then` is the `…Shown` variant holding `as_unlit` of what `am` printed.

- [ ] **Step 3: Run it to see it pass, then see it fail on a wrong view**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_recording_reads.py`
Expected: PASS, `310 passed` (309 rows and the B6 test), in about 4 s.

The support code it exercises already exists, so prove the test can fail: in `tests/modules/runstore/recordings.py`, temporarily change `status_view`'s `tree["stories"] = data["stories"]` to `tree["stories"] = data["stories"][:0]`, run `timeout 300 uv run pytest -q tests/modules/runstore/application/test_recording_reads.py -x`, and expect a FAIL on the first `status` row with a diff in `stories` and `rows`. Undo the change, run the same command again, and expect `310 passed`. Then run `git diff --stat tests/modules/runstore/recordings.py` and expect no output.

- [ ] **Step 4: Run the gates**

Run:
```bash
uv run ruff check
timeout 600 uv run xarch check --strict
timeout 900 uv run pytest -q
```
Expected: `All checks passed!`; `OK: no violations` with no `strict:` finding; all tests pass (about 7167).

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runstore/application/test_recording_reads.py
git commit -m "runstore: the outside proof's print: the controller prints what am printed from the recorded view (f2717cab)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: The map page and the README row

**Files:**
- Create: `docs/project/engine-test-map/outside_proof.md` (written by the script below)
- Modify: `docs/project/engine-test-map/README.md` (the Milestone 2 table, the line after it, and the Milestone 2 findings after item 158)

**Interfaces:**
- Consumes (Tasks 1-3): `recordings.scenarios`, `recordings.answered`, `recordings.reads`, `recordings.driven_reads`, `recordings.NOT_PROVED`, and the test names `test_a_recordings_events_load_into_the_recorded_view` (`L1`) and `test_a_driven_read_prints_what_am_printed` (`P1`).
- Produces: nothing code uses.

- [ ] **Step 1: Write the page**

Save this script outside the repository as `/tmp/outside_proof_page.py` and run it from the repository root with `uv run python /tmp/outside_proof_page.py`. It writes the whole page, its `Proved` and `Not proved` tables generated from the support file so they match the tests row for row:

```python
from pathlib import Path

from tests.modules.runstore import recordings

PAGE = Path("docs/project/engine-test-map/outside_proof.md")
answered = [read for scenario in recordings.scenarios() for read in recordings.answered(scenario)]
refused = [read for scenario in recordings.scenarios() for read in recordings.reads(scenario) if read.entry["exit_code"] != 0]
driven = recordings.driven_reads()


def cell(text: str) -> str:
    return "`" + text.replace("|", "\\|") + "`"


proved = [
    f"| {cell(read.scenario)} | {'—' if read.run is None else cell(read.run)} | {cell(' '.join(read.entry['argv']))} "
    f"| {cell(f'L1[{read.id}]')} | {cell(f'P1[{read.id}]')} |"
    for read in driven
]
not_proved = [
    f"| {cell(key.split('/', 1)[0])} | {cell(key.split('/', 1)[1]) if '/' in key else 'every read'} | {reason} |"
    for key, reason in sorted(recordings.NOT_PROVED.items())
]
head = f"""# Outside proof: the recordings of milestone 0

Source: card `f2717cab`; the recordings of milestone 0, `tests/scenario/recordings/*.json` (not `seams/`); design §7
l. 172. The card names no `am` test file, so this page has no `am` test rows.

The proof is two tests chained through the recorded view that `tests/modules/runstore/recordings.py` builds from what
`am` printed:

- `L1` is `tests/modules/runstore/adapters/test_recording_loads.py::test_a_recordings_events_load_into_the_recorded_view`.
  The recording's events are inserted into a fresh `runs.db` through `DbEvents.insert`, every run's projection is
  rebuilt through `DbRunStore.rebuild_from_events`, and the reader the wiring uses answers with the recorded view.
- `P1` is `tests/modules/runstore/application/test_recording_reads.py::test_a_driven_read_prints_what_am_printed`. The
  real `RunstoreController`, given the recorded view by `tests/fakes/` readers, returns the `…Shown` variant whose
  `data`, printed as the CLI prints it, is `as_unlit` of what `am` printed.

Of the {len(answered) + len(refused)} reads the recordings hold, {len(refused)} are refusals (`exit_code` 3, all of
them `logs`), {len(driven)} are driven, and {len(answered) - len(driven)} are not proved ({len(recordings.NOT_PROVED)}
`NOT_PROVED` entries, a recording's entry covering each of its reads). `L0`
(`test_every_answered_read_with_a_blocker_is_not_proved_for_one_of_its_blockers` and its two neighbours) fails the
gate for a read that is neither.

## Findings

1. **Story order across a resume.** `resume_killed_milestone`'s status, read after the run was killed and resumed,
   lists story `<uuid:5>` before `<uuid:4>`. The events give `<uuid:4>` first (`gseq` 104 before 161), and a
   projection rebuilt from them, `am`'s or `unlit`'s, keeps that order: `am`'s order came from rows its live run wrote
   across the resume, which no event records. The read is not proved (`STORY_ORDER`). Flagged for the maintainer:
   milestone 5's replay of the run itself is where `unlit`'s live order can be held to `am`'s.
2. **The split proof.** No tier both loads through the store and runs the controller, so the proof is `L1` and `P1`
   chained through the recorded view, not one test (spec, Calls flagged 1). The last link, `{{"ok": true, "data"}}`
   and exit 0, is `engine_show`'s, proved by `tests/acceptance/test_{{status,runs,events,logs}}.py`; here it is checked
   against the recordings only (`test_every_driven_read_was_printed_ok_with_exit_code_0`). Flagged for the
   maintainer.
3. **Rows that are not events.** A lease row (8 reads) and a control-request row (10 reads) are written beside the
   events, never rebuilt from them, so a read that shows one is not proved. A later card could write them through
   `DbLeases` and give the controller a clock and processes that reproduce the recorded liveness. Flagged for the
   maintainer.
4. **Reads before the last event.** The `feed_*` family reads each run's status and events before the next run
   starts (34 reads). A store holding every event answers them with a later head, so they are not proved; the card
   proves the end-of-scenario reads. None, by design.
5. **The lane form.** A lane-form recording leaves every time unranked (`<lane-time:FORM>`), so the newest-first order
   of a listing of two runs cannot be rebuilt (10 listings). Its other reads are driven: every lane time stands for
   one instant. None, by design.
6. **`contract_reset` is driven.** The spec expected its whole recording in `NOT_PROVED`; its runs' `gseq` interleave
   (`51..133` beside `87..130`) but together are exactly `1..133`, so one store holds them, and every read but one
   (a control request) is proved. None.
7. **`am`'s data folder.** Attempt paths read `<tmp>/sandbox/data/agent-manager/...` because they come from the loaded
   events, so the store prints them as recorded and no rename is needed on the expected side
   ([test_paths.md, Finding 3](test_paths.md#findings)). An `unlit` run writes `data/unlit/...`; milestone 5's replay
   maps it. None, by design.
8. **No rename beyond `as_unlit`.** No driven read holds `am`, `AM_X` or `am-key:`, so `as_unlit` changes nothing in
   them, and no further rename was needed. None.

## Proved

| recording | run | read | load row (`L1` id) | print row (`P1` id) |
|---|---|---|---|---|
"""
tail = """
## Not proved

| recording | read | reason |
|---|---|---|
"""
classes = """
These classes are not reads in the sense of the spec (B1), so they have no `NOT_PROVED` entry:

- every `commands[]` entry: it ran mid-scenario against a store whose state at that moment the final events do not
  pin down; its argument and refusal variants are proved per command by `tests/acceptance/test_{status,runs,events,logs}.py`;
- the refusals: the 46 `logs` reads whose `exit_code` is 3 (`one_card_run` and the `wiring_*` recordings), proved by
  `tests/acceptance/test_logs.py`;
- `streams` (`watch --follow`) and `watch` commands, which belong to `watch`;
- the write-side commands (`run`, `resume`, `pause`, `cancel`, `reset`), which belong to milestone 5 (design §7 l. 175);
- `store_busy_exit_3`'s exit 3, which comes from a held write lock, not from events;
- `contract_backup`'s `backup` command, proved by card 03.2.5.7 (its final reads are driven here);
- each run's `final_status`, `board` and `git`, which are not read-command output (`board` and `git` belong to
  milestone 5).
"""
PAGE.write_text(head + "\n".join(proved) + "\n" + tail + "\n".join(not_proved) + "\n" + classes, encoding="utf-8")
print(len(proved), len(not_proved))
```

Expected output: `309 69`.

- [ ] **Step 2: Check the page**

Run:
```bash
grep -c '^| `' docs/project/engine-test-map/outside_proof.md
grep -n '^## ' docs/project/engine-test-map/outside_proof.md
grep -c 'P1\[' docs/project/engine-test-map/outside_proof.md
```
Expected: `378` (309 proved rows and 69 not-proved rows); the headings `## Findings`, `## Proved`, `## Not proved`, in that order; `309`.

- [ ] **Step 3: Add the README row**

In `docs/project/engine-test-map/README.md`, replace

```markdown
| [test_cli_backup.md](test_cli_backup.md) | `tests/test_cli_backup.py` | `c9e05028` | 5 | 5 | 0 | 0 |
```

with

```markdown
| [test_cli_backup.md](test_cli_backup.md) | `tests/test_cli_backup.py` | `c9e05028` | 5 | 5 | 0 | 0 |
| [outside_proof.md](outside_proof.md) | — (the recordings of milestone 0) | `f2717cab` | — | 309 | 81 | 0 |

The `outside_proof.md` row counts reads, not tests: it maps no `am` test file, so `Tests` is `—`; `Mapped` is its 309
driven reads and `Left` its 81 reads not proved (69 `NOT_PROVED` entries).
```

- [ ] **Step 4: Add the findings**

In the same file, replace

```markdown
158. As item 152. [test_cli_backup.md, Finding 2](test_cli_backup.md#findings)
```

with

```markdown
158. As item 152. [test_cli_backup.md, Finding 2](test_cli_backup.md#findings)

**outside_proof.md (card `f2717cab`)**

159. `resume_killed_milestone`'s story order across a resume came from rows `am`'s live run wrote, not from events, so
     the read is not proved. Flagged for the maintainer. [outside_proof.md, Finding 1](outside_proof.md#findings)
160. The outside proof is two tests chained through the recorded view, not one. Flagged for the maintainer.
     [outside_proof.md, Finding 2](outside_proof.md#findings)
161. A read that shows a lease or a control request is not proved: neither row is an event. Flagged for the
     maintainer. [outside_proof.md, Finding 3](outside_proof.md#findings)
162. Reads made before a scenario's last event, and lane-form listings of two runs, are not proved. None, by design.
     [outside_proof.md, Findings 4 and 5](outside_proof.md#findings)
163. The attempt paths keep `am`'s data folder, as the events hold it. None, by design.
     [outside_proof.md, Finding 7](outside_proof.md#findings)
```

- [ ] **Step 5: Run the gates**

Run:
```bash
uv run ruff check
timeout 600 uv run xarch check --strict
timeout 900 uv run pytest -q
git status --short
```
Expected: `All checks passed!`; `OK: no violations`; all tests pass; `git status` shows only `docs/project/engine-test-map/outside_proof.md` (new) and `docs/project/engine-test-map/README.md` (modified).

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/outside_proof.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: outside_proof.md, 309 reads proved and 81 not proved; findings 159-163 (f2717cab)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

| Spec item | Where |
|---|---|
| B1 driven reads, conditions (a)-(d), `NOT_PROVED`, completeness `L0` | Task 1: `answered`, `blockers`, `NOT_PROVED`, the three `L0` tests; conditions (a) `answered`, (b) `NO_RUN`, (c) `REPLACED`, (d) `LEASE`; added `REQUEST`, `EARLY`, `LANES`, `UNDRIVEN_STATUS` (see "What the prototype found") |
| B2 substitution, bijection, `as_unlit`, printing, no `resolve`/`cwd`/`environ` | Task 1: `Substitution`, `printed`, `as_unlit`; `S1` round trip per driven recording and the `as_unlit` table; `RECORDINGS` is `Path(__file__)`-relative |
| B3 recorded views | Task 2: `status_view`, `runs_view`, `events_view`, `logs_view` |
| B4 load through public adapter methods, assertions L1 | Task 2: `_load`, `_status`, `_runs`, `_events`, `_logs`, `test_a_recordings_events_load_into_the_recorded_view` |
| L2 gseq kept, no lease row | Task 2: `test_a_loaded_recording_keeps_every_gseq_and_leaves_no_lease` |
| B5 print through the real controller over fakes | Task 3: `test_a_driven_read_prints_what_am_printed` |
| B6 `ok` and exit 0 | Task 3: `test_every_driven_read_was_printed_ok_with_exit_code_0` |
| B7 differences | `STORY_ORDER` in `FINDINGS`, the page's Findings 1 and 7; the stop rule in Task 2 Step 5 |
| B8 map page, README row | Task 4 |
| Runtime, cache only above about 20 s | measured 16 s + 4 s; no cache |
| Out of scope untouched | Global Constraints; Task 4 Step 5's `git status` check |
<!-- task-pipeline: validated -->
