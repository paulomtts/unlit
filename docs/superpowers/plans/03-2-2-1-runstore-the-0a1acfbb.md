# 03.2.2.1 runstore: the journal line and its event kinds — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `store/journal.py:1-178` into `unlit`: the journal line envelope `JournalLine`, its ten event
kinds, `NODE_KINDS`, `JOURNAL_NAME`, the `ts` text and the three journal errors into the runstore domain, the path
into `StoreLayout`, and the journal file reader as the adapter `JournalFile`, with `am`'s behaviour unchanged; map
`am`'s 39 journal tests.

**Architecture:** `unlit/modules/runstore/domain/journal.py` holds the `pydantic` values (`EventKind`, `NODE_KINDS`,
`JOURNAL_NAME`, `JournalLine` with the classmethod `from_record` and the static method `ts_text`, the private
`_UnknownEventLine`). The errors join `domain/errors.py`. `StoreLayout.journal_path(run_id)` names the file.
`unlit/modules/runstore/adapters/journal_file.py` holds `JournalFile(layout, files, run_id)`, which reads the file
through `unlit.infra.files.LocalFiles.read_text`, cuts it at `\n` only, and hands each decoded value to
`JournalLine.from_record` (an adapter may not import `pydantic`).

**Tech Stack:** Python 3.13, `pydantic` 2, `pytest`, `ruff`, `xarch` (profile `architecture/unlit/unlit.yaml`), `uv`.

**Spec:** `docs/superpowers/specs/03-2-2-1-runstore-the-0a1acfbb.md` (also reproduced in full, headings demoted one
level, in the section *The spec* below). Read it before starting; the plan argues from it. `am` is the read-only
checkout `/home/mtts/Code/agent-manager-pin` at `74cc2a0`: read it, never edit, import or install it.

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run `uv run xarch where <path>` before creating any file (every new path below was checked while planning: the two
  production files are `domain/` and `adapters/` of module `runstore`, the two test files are unit tier).
- No `#` comments in code or tests; docstrings state contracts only; lines at most 140 characters (`ruff.toml`).
- A move may change layout, never behaviour: each name does what `am:src/agent_manager/store/journal.py:15-178` does.
- The event line and its ten kinds are a frozen contract: kind names, field names, field types and the JSON text of
  `ts` do not change. The two error messages are `f"no journal for run {run_id!r} at {path}"` and
  `f"{path}:{number}: line is not JSON: {error}"`, unchanged.
- `pydantic` is allowed in runstore's `domain/`, never in its `adapters/` (`parts.adapters.imports.libraries`). A test
  file may import `pydantic.ValidationError` (checked while planning: both test files pass `xarch check --strict`).
- `domain/` holds classes and constants only: a top-level function there fails `xarch check --strict`
  (`parts.domain.holds`; checked while planning). So `ts_text` is `JournalLine.ts_text`, a static method (see
  *Calls flagged by the plan*, 1).
- The engine speaks as `unlit` where a person sees the name (`am` in a docstring becomes `unlit`); no other word
  changes.
- No port is added; nothing in `application/`, `contract/`, `domain/published.py`, `kernel/`, `bootstrap/`.
  `RunsDatabase`, `DbProjects`, `LocalRunTree`, `BusyRetry`, `LocalFiles`, the profile, `pyproject.toml`,
  `tests/scenario/`, `tests/architecture/test_rules.py` and the `am` checkout are not changed.
- Tests: no `.resolve()` or `.absolute()`, no environment reads, no private names imported, nothing skipped or
  xfailed, no wall-clock assertion; a table row is `pytest.param(..., id="<what it shows>")`; loops and `try` live in
  module-level helpers, not test bodies; adapter tests use real files under `tmp_path` with a real `LocalFiles()`.
- `ruff`'s `PT` rules apply: `parametrize` names are one comma-separated string, values a list; a `pytest.raises`
  block holds one simple statement.
- Never `pkill`/`killall`/`kill` by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

The spec's own five candidates (a non-JSON line ending in `\n` or not last is never skipped; lines cut at `\n` only;
an unknown kind skipped only with a positive `seq`; a missing journal creates nothing; `ts_text` writes `Z` and no
fraction on a whole second) are pinned by T4 rows 14, 18, 16, 10, 13 and T1 rows 4, 7. These five are what the spec
implies but its tests do not reach; each has a test in the task that owns the code:

1. **Two lines with the same `seq`** (a journal a crashed writer re-appended to): the sort is stable, so they come
   back in file order, neither dropped — `test_lines_with_the_same_seq_keep_their_file_order` (Task 2).
2. **An empty (zero-byte) journal file, or one of only whitespace with an unterminated blank tail**: an empty journal,
   `[]`, not `MissingJournalError` and not corrupt — rows `an-empty-file` and
   `only-whitespace-and-an-unterminated-blank` of `test_a_journal_of_only_blank_lines_reads_as_empty` (Task 2).
3. **A folder where the journal file should be**: the `OSError` of the read (`IsADirectoryError`) comes out as it is,
   not `MissingJournalError` — `test_a_folder_in_the_journal_place_raises_its_os_error` (Task 2).
4. **`ts_text` of a `ts` in another zone**: the offset is kept (`+02:00`), not turned to UTC, and still round-trips —
   row `another-offset-is-kept-not-turned-to-utc` of `test_ts_text_is_how_a_journal_line_writes_its_ts` (Task 1).
5. **A CRLF journal with a torn tail, read with `ignore_torn_tail`**: the `\r\n` lines read and the tail is skipped —
   row `crlf-with-a-torn-tail` of `test_lines_end_only_at_a_newline` (Task 2).

## Calls flagged by the plan (beyond the spec's own)

1. **`ts_text` is `JournalLine.ts_text`, a static method, not a module function.** The spec's B1 puts `ts_text` at the
   top level of `domain/journal.py`; `xarch check --strict` then reports `ts_text is a function at the top level, but
   domain/ of modules/runstore holds classes (parts.domain.holds)` with the fix "make ts_text a method of the class
   whose rule it is" (checked while planning). The rule is the line's (how a `JournalLine` writes its `ts`), so it
   moves onto `JournalLine`. Name, argument, return and text are unchanged; callers write `JournalLine.ts_text(ts)`.
   The map's *Where each name went* and Finding 7 record it.
2. **The form-feed case is its own test**, `test_a_form_feed_does_not_end_a_line`, not a row of
   `test_lines_end_only_at_a_newline`: it raises where the other rows read, and a `pytest.raises` cannot sit in a table
   whose other rows return. Same proof as the spec's row.
3. **`am:223` is `reshaped`, not `moved`:** its test gains two rows (Review Focus 2).
4. **Added is 10, not 7:** the spec's 7 (`D` 5, 6, 7; `E` 8; `L` 9; `A` 18, 19) plus the form-feed test (call 2), the
   same-`seq` test and the folder test (Review Focus 1, 3). Review Focus 2, 4 and 5 are rows of tests already counted.

## The spec

## 03.2.2.1 runstore: the journal line and its event kinds — spec

Card `0a1acfbb`, milestone 2 (`runstore`) of phase 03, the first subtask of story S2 (`86b34d2b`). Built on card
`36516290` (03.2.1.3, head `e1a7181`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

### Intent

`am:store/journal.py:1-178` comes over: the line envelope `JournalLine`, its ten event kinds `EventKind`, the five
node kinds `NODE_KINDS`, `ts_text`, `JOURNAL_NAME`, `JournalError` with `MissingJournalError` and `CorruptJournalError`,
and the journal file reader `Journal`. Each does what it does in `am`; only the layout changes:

- **The envelope and its kinds** (`EventKind`, `NODE_KINDS`, `JournalLine`, `ts_text`, `JOURNAL_NAME`) are values
  validated with `pydantic`, no I/O: they go to the runstore domain, `unlit/modules/runstore/domain/journal.py`.
- **The three errors** join the module's other errors in `unlit/modules/runstore/domain/errors.py`.
- **The reader** touches a file, so it becomes a runstore adapter, `JournalFile` in
  `unlit/modules/runstore/adapters/journal_file.py`, which finds the file through `StoreLayout` (not
  `paths.data_path()`) and reads it through `unlit.infra.files.LocalFiles`. An adapter may not import `pydantic`
  (verified: `parts.adapters.imports.libraries`), so the one step of `_scan` that names a `pydantic` model, deciding
  whether a decoded line is a known line, a skippable unknown one, or an error, moves onto the envelope as
  `JournalLine.from_record`.

`am:store/journal.py:181-328` (`_ENVELOPE_KEYS`, `VerbatimLine`, `VerbatimJournal`, `UnimportableLineError`, `_is_int`,
`_verbatim`, `read_verbatim`) exists only for `am migrate` and is not brought over (design l. 100-101).

The card creates `docs/project/engine-test-map/test_journal.md` for the 39 test functions of
`am:tests/store/test_journal.py` and adds its row and findings to `docs/project/engine-test-map/README.md`.

### Inherited constraints

| Constraint | Source |
|---|---|
| The event line and its ten kinds are a frozen contract: kind names, field names, field types and the JSON text of `ts` do not change | design l. 66-68; card |
| `runstore` takes `store/*` except `legacy`; `migrate` and `export` are not brought over | design l. 100-101, 144; card |
| `pydantic` stays where records are validated on the way in or out, the event line among them; allowed in runstore's `domain/`, not in its `adapters/` | design l. 57-59, 152-154; profile `checks.pydantic-only-in-engine-domains`, `parts.adapters.imports.libraries` |
| Pure code to `domain/`; code that touches the outside to `adapters/`; an adapter imports an `infra/` client (`parts.adapters.imports.must`) | design l. 138-140; card; `xarch where` |
| A move may change layout, never behaviour | design l. 161-162; card |
| The engine speaks as `unlit` where a person, an agent or a repository sees the name; no other word changes | design l. 112-116; card |
| No `#` comments, contract-only docstrings, every guard on, the profile not loosened | design l. 60; card |
| A port lands only in the card whose own code first uses it: no application code uses the reader here, so this card adds no port | card |
| Tests reshaped into this repository's tiers and shapes; no private names; nothing skipped or xfailed; no wall-clock assertion | design l. 177-181; card |
| The test map: every `am` test this card names, against the `unlit` test that proves the same thing, or `left` with the reason; an unproved behaviour is a finding | design l. 186-191; card |
| `tests/scenario/` is frozen | design l. 192; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of this card | design l. 54-56; card |

### Placement (verified with `uv run xarch where`)

| What | Goes to | Why |
|---|---|---|
| `JOURNAL_NAME`, `EventKind`, `NODE_KINDS`, `JournalLine`, `ts_text` (`am:15-84`), with the private `_TS`, `_EVENT_KINDS`, `_UnknownEventLine` (`am:68`, `:77`, `:87-99`) | `unlit/modules/runstore/domain/journal.py` | domain: a value and its validation, no database, no clock; `pydantic` allowed |
| The classification step of `Journal._scan` (`am:154-163`) | `JournalLine.from_record`, a classmethod in the same file | it names `_UnknownEventLine` and `JournalLine.model_validate`'s errors; the adapter may not import `pydantic` and no file may read another's private name |
| `JournalError`, `MissingJournalError`, `CorruptJournalError` (`am:36-45`) | `unlit/modules/runstore/domain/errors.py` | "the errors the module's rules raise, each named for the module's thing" (domain litmus); beside `StoreSchemaError` and `StoreBusyError` |
| `<data dir>/runs/<run_id>/journal.jsonl` (`am:112`) | `StoreLayout.journal_path(run_id)` in `unlit/modules/runstore/domain/store_layout.py` | where the store's files are is `StoreLayout`'s; `paths.data_path()` is not brought over |
| `Journal` (`am:102-178`) | `JournalFile` in `unlit/modules/runstore/adapters/journal_file.py` | reads a file: an adapter; renamed so the adapter is not mistaken for the domain file of the same stem (flagged, 1) |

Nothing goes to `application/ports/`, `application/logic/`, `contract/`, `domain/published.py`, `kernel/` or
`bootstrap/`. `RunsDatabase`, `DbProjects`, `LocalRunTree`, `BusyRetry` and `LocalFiles` are not changed.

### Behaviour

#### B1. `unlit/modules/runstore/domain/journal.py`

| Name | Behaviour |
|---|---|
| `JOURNAL_NAME = "journal.jsonl"` | The file name of a run's journal in the run's folder. |
| `EventKind` | `Literal["run_upsert", "story_upsert", "subtask_upsert", "phase_upsert", "attempt_upsert", "control_requested", "control_handled", "lease_acquired", "lease_taken_over", "claim_conflict"]`, in that order. Its docstring is `am:29-33`'s: the five `*_upsert`s each record one node of the run tree, a status transition being the same node recorded again; the other five record lease and control facts in the `events` table only, no tree reader folds them, and none is ever written to a journal file. |
| `NODE_KINDS: frozenset[str]` | Exactly the five `*_upsert` kinds; a subset of `EventKind`. |
| `JournalLine` | A `pydantic` `BaseModel`, `model_config = ConfigDict(extra="forbid")`, fields in this order: `seq: int = Field(gt=0)`, `ts: datetime`, `run_id: str = Field(min_length=1)`, `event: EventKind`, `story: str \| None = None`, `card: str \| None = None`, `phase: str \| None = None`, `attempt: int \| None = None`, `payload: dict[str, Any] = Field(default_factory=dict)`. Any other key raises `pydantic.ValidationError` naming the key; so do a `seq` of `0` or below, an empty `run_id`, an `event` outside `EventKind`, and a missing `seq`, `ts`, `run_id` or `event`. `payload` is an untyped dict: any key inside it passes through. Validated as `pydantic` validates it (lax mode, as in `am`). |
| `JournalLine.from_record(record: object) -> JournalLine \| None` (classmethod) | The decision of `am:154-163`, given one decoded JSON value. If `record` is a `dict` whose `"event"` is a `str` outside `EventKind`: validate it as `_UnknownEventLine` (`extra="ignore"`, only `seq: int = Field(gt=0)`) and return `None`; a missing or non-positive `seq` raises `ValidationError` naming `seq`, everything else on the line is ignored (a bad `ts`, an unknown envelope key, a non-string `story`, a non-int `attempt`, any payload). Otherwise return `JournalLine.model_validate(record)`: a `dict` with no `"event"`, a `null` or non-string `event`, a list, `null`, a number or a string raises `ValidationError`. |
| `ts_text(ts: datetime) -> str` | `TypeAdapter(datetime).dump_python(ts, mode="json")`: `ts` exactly as a `JournalLine` writes it in JSON mode, e.g. `2026-10-07T05:48:08.123456Z`; a whole second has no fraction (`2026-10-07T05:48:08Z`). A `JournalLine` given that text as `ts` equals the one given the `datetime`. |

#### B2. The errors, `unlit/modules/runstore/domain/errors.py`

| Name | Behaviour |
|---|---|
| `JournalError(RuntimeError)` | "The journal could not be read as an append-only log of this run." No `__init__` of its own. |
| `MissingJournalError(JournalError)` | "There is no journal file for this run: a missing run, not an empty one." |
| `CorruptJournalError(JournalError)` | "A journal line is not JSON. Names the file and the 1-based line number." |

#### B3. `StoreLayout.journal_path(run_id: str) -> Path`

`self.run_path(run_id) / JOURNAL_NAME`. Docstring: "The journal file of the run `run_id`, `journal.jsonl` in the run's
folder." Like every `StoreLayout` name, it reads and creates nothing.

#### B4. `JournalFile`, `unlit/modules/runstore/adapters/journal_file.py`

`JournalFile(layout: StoreLayout, files: LocalFiles, run_id: str)`. Public attributes `run_id` (the given id) and
`path` (`layout.journal_path(run_id)`). Constructing one creates nothing and reads nothing: no folder appears, the
data folder included, and a missing, torn or corrupt file raises only from `read`.

`read(self, *, ignore_torn_tail: bool = False) -> list[JournalLine]` (`am:114-178`):

1. `text = files.read_text(path)`. `None` (no file) raises `MissingJournalError(f"no journal for run {run_id!r} at
   {path}")`, with or without `ignore_torn_tail`, and creates nothing. A file that is not valid UTF-8 raises the
   `UnicodeDecodeError` of the read, as in `am`, wherever the bad byte is. Other `OSError`s raise as they are.
2. The lines are the text cut after each `\n`: a last piece with no `\n` is the last line; an empty file has no lines.
   This is what `am`'s `readlines()` gives on a text-mode file: `read_text` has already turned `\r\n` and `\r` into
   `\n`, and no other character ends a line (not `\x0c`, `\x1c`, `\x85` or ` `, which `str.splitlines` would cut
   at). Lines are numbered from 1.
3. A line that is only whitespace is skipped.
4. Every other line is `json.loads`ed. If that fails: when `ignore_torn_tail` is set, the line is the last one and it
   does not end in `\n`, it is skipped; otherwise `CorruptJournalError(f"{path}:{number}: line is not JSON:
   {error}")` is raised **from** the `json.JSONDecodeError`. A non-JSON line that ends in `\n`, or is not the last,
   raises even with `ignore_torn_tail`.
5. The decoded value goes to `JournalLine.from_record` (B1): `None` skips the line; a `ValidationError` propagates
   unchanged (it is not wrapped in a `JournalError`, as in `am`).
6. The kept lines are returned sorted by `seq` (stable), whatever the file order.

The class docstring states the reader's contract (B4 above, in `am:103-108`'s and `am:117-134`'s words, with `am`
written `unlit` and `paths.data_path()` written as the layout's data folder). `read`'s docstring states steps 1-6
briefly. `_scan`'s split into a private helper is the implementer's choice; no test names it.

#### Docstring wording

`am`'s docstrings come over with `am` written `unlit` ("a newer `unlit` may have journalled an event kind this
version's `EventKind` does not list", "as an older `unlit` wrote it"). References to `am`'s own documents and names
that do not exist here are dropped, not renamed: "the §9 tree" becomes "the run tree", "`models._Model`" becomes "the
run records". The module docstring is not carried (the repository's files have none); `am:1-3`'s sentence that the
files an older version wrote are read, never changed, moves to `JournalFile`'s docstring. Kind names, field names and
the two error messages are unchanged.

#### Error paths, in one place

- No journal file: `MissingJournalError` naming the run id and the path; nothing created.
- A non-JSON line, not a skippable torn tail: `CorruptJournalError` naming `path:line:`, from the decode error.
- A JSON line that is not a valid envelope (unknown envelope key on a known event, missing or non-string `event`, not
  an object, bad `seq`, empty `run_id`, bad `ts` on a known event): `pydantic.ValidationError`, unwrapped.
- A line with an unknown string event and no positive `seq`: `pydantic.ValidationError` naming `seq`.
- Bytes that are not UTF-8: `UnicodeDecodeError`, unwrapped.

### Tests

Every test is unit tier: `xarch where` gives each path below the unit tier. Adapter tests use real files under
`tmp_path` with a real `LocalFiles()`, as `tests/modules/runstore/adapters/test_local_run_tree.py` does. No test reads
the environment, calls `.resolve()`, imports a private name, or asserts time. A test file may import
`pydantic.ValidationError` (checked: only production adapter code is barred from `pydantic`). Rows sharing a shape are
one parametrized table, each row a `pytest.param(..., id="<what it shows>")`.

#### T1. `tests/modules/runstore/domain/test_journal.py` (unit: pure values)

Constants: `RUN_ID = "run-2026-09-23-01"`; `TS = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)`; `_record(seq=1,
event="run_upsert", **changes) -> dict` (every envelope key, `ts` `"2026-09-23T10:00:00+00:00"`, coordinates `None`,
`payload` `{}`, then `changes`).

1. `test_the_event_kinds_are_the_ten_frozen_kinds` (`am:47`, reshaped): `set(get_args(EventKind))` is the ten names;
   `JOURNAL_NAME == "journal.jsonl"`.
2. `test_node_kinds_are_the_five_tree_upserts` (`am:74`, moved).
3. `test_a_journal_line_of_a_lease_or_control_kind_validates_and_is_no_node_kind`, 5 rows (`am:91`, moved).
4. `test_ts_text_is_how_a_journal_line_writes_its_ts`, 2 rows `with-a-fraction` (`..., 123456` →
   `"2026-10-07T05:48:08.123456Z"`) and `a-whole-second` (→ `"2026-10-07T05:48:08Z"`) (`am:410`, reshaped from a loop
   to a table): `ts_text(ts) == text == line.model_dump(mode="json")["ts"]`, and the line built from `text` equals the
   one built from `ts`.
5. `test_a_journal_line_refuses_a_bad_envelope` (added), rows: `unknown-key` (`operator="someone"`, the message holds
   `operator`), `seq-zero`, `seq-negative`, `empty-run-id`, `unknown-kind` (`event="future_upsert"` on the model
   itself), `no-ts`: each `JournalLine.model_validate(...)` raises `ValidationError`.
6. `test_from_record_keeps_a_known_line_and_skips_an_unknown_kind` (added), rows: `known` (returns a `JournalLine`
   equal to `JournalLine.model_validate(record)`), `unknown-kind` (returns `None`), `unknown-kind-with-anything-else`
   (`ts="not a timestamp"`, `story=123`, `attempt="first"`, `operator="someone"` → `None`).
7. `test_from_record_refuses_what_it_cannot_skip` (added), rows: `unknown-kind-without-seq`, `unknown-kind-seq-zero`
   (both: the message holds `seq`), `unknown-envelope-key-on-a-known-kind` (holds `operator`), `no-event`,
   `null-event`, `int-event`, `array` (`["future_upsert"]`), `json-null` (`None`), `a-string` (`"run_upsert"`): each
   raises `ValidationError`.

#### T2. `tests/modules/runstore/domain/test_errors.py` (unit, added to the existing file)

8. `test_the_journal_errors_are_runtime_errors` (`am:47`'s `issubclass` lines, reshaped): `JournalError` subclasses
   `RuntimeError`; `MissingJournalError` and `CorruptJournalError` subclass `JournalError`.

#### T3. `tests/modules/runstore/domain/test_store_layout.py` (unit, one row added)

9. A row `the journal is journal.jsonl in the run's folder` in `test_the_store_files_are_named_under_the_data_folder`:
   `LAYOUT.journal_path("run-abc") == Path("/d/runs/run-abc/journal.jsonl")` (added; `am:208`'s path assertion).

#### T4. `tests/modules/runstore/adapters/test_journal_file.py` (unit: the adapter on real files)

Helpers: `RUN_ID`, `LINE_TS = "2026-09-23T10:00:00+00:00"`; `_line(seq, i) -> dict` (a known `run_upsert` line of
`RUN_ID`, every envelope key, payload `{"i": i}`, as `am:tests/legacyhelpers.py:360` builds it); `_unrecognised(seq,
**extra) -> dict` (event `"future_upsert"`, payload `{"anything": "at all"}`, `extra` applied); `_journal(data,
*records, tail="", run_id=RUN_ID) -> JournalFile` (writes `"".join(json.dumps(r, sort_keys=True) + "\n" for r in
records) + tail` as UTF-8 bytes to `StoreLayout(data).journal_path(run_id)`, parents created, and returns the reader;
`am:tests/legacyhelpers.py:382`); `_reader(data, run_id) -> JournalFile` (no file written). `data` is `tmp_path /
"data"` throughout.

10. `test_constructing_a_journal_creates_and_reads_nothing` (`am:208`, reshaped): `run_id`, `path ==
    StoreLayout(data).journal_path("never-ran")`, `data` does not exist after construction; a reader of a file whose
    second line is `this is not json` is built without error and raises `CorruptJournalError` holding
    `f"{path}:2:"` only on `read()`.
11. `test_a_journal_of_only_blank_lines_reads_as_empty` (`am:223`, moved).
12. `test_read_returns_lines_in_seq_order_not_file_order` (`am:229`, moved).
13. `test_a_missing_journal_raises_and_creates_nothing`, 2 rows `default` / `ignore-torn-tail` (`am:238`, `:291`,
    `:297`, reshaped): `MissingJournalError` whose message holds the run id and `str(path)`; `data` does not exist
    after.
14. `test_a_line_that_is_not_json_is_corrupt_and_named`, rows (each: `CorruptJournalError`, message holds
    `str(path)` and the line marker, `__cause__` a `json.JSONDecodeError`):

    | id | records | tail | `ignore_torn_tail` | marker | from |
    |---|---|---|---|---|---|
    | `a-bad-line` | `_line(1, 0)` | `"this is not json\n"` | no | `:2:` | `am:246` |
    | `a-truncated-terminated-final-line` | `_line(1, 0)` | `'\n{"seq": 2, "run_id": "run-2026\n'` | no | `:3:` | `am:256` |
    | `a-torn-tail-not-ignored` | `_line(1, 0)` | `'{"seq": 2, "run_id"'` | no | `:2:` | `am:275` |
    | `a-bad-line-before-a-torn-tail` | `_line(1, 0)` | `'this is not json\n{"seq": 3'` | yes | `:2:` | `am:283` |
    | `a-torn-tail-after-an-unknown-kind` | `_line(1, 0)`, `_unrecognised(2)` | `'{"seq": 3, "run_id"'` | no | `:3:` | `am:398` |
    | `a-terminated-bad-last-line-ignoring` | `_line(1, 0)` | `"this is not json\n"` | yes | `:2:` | added |

15. `test_read_skips_blank_lines_torn_tails_and_unknown_kinds`, rows (each: the payload `i`s and `seq`s read back):

    | id | records | tail | `ignore_torn_tail` | `i`s / `seq`s | from |
    |---|---|---|---|---|---|
    | `a-blank-final-line` | `_line(1, 0)` | `"\n"` | no | `[0]` / `[1]` | `am:256` |
    | `a-torn-tail-ignored` | `_line(1, 0)` | `'{"seq": 2, "run_id"'` | yes | `[0]` / `[1]` | `am:275` |
    | `an-unknown-kind` | `_line(1, 0)`, `_unrecognised(2)`, `_line(3, 2)` | — | no | `[0, 2]` / `[1, 3]`, every event `run_upsert` | `am:327` |
    | `an-unknown-kind-with-anything-else` | `_line(1, 0)`, `_unrecognised(2, operator=..., ts="not a timestamp", story=123, attempt="first", payload={...})` | — | no | `[0]` / `[1]` | `am:337` |
    | `a-torn-tail-and-an-unknown-kind` | `_line(1, 0)`, `_unrecognised(2)` | `'{"seq": 3, "run_id"'` | yes | `[0]` / `[1]` | `am:398` |

16. `test_a_line_that_is_no_valid_envelope_raises_a_validation_error`, rows (each: `pydantic.ValidationError` from
    `read()`, and from `read(ignore_torn_tail=True)` too):

    | id | the second line | the message holds | from |
    |---|---|---|---|
    | `an-unknown-envelope-key` | `{**_line(2, 1), "operator": "someone"}` | `operator` | `am:267` |
    | `an-unknown-kind-without-seq` | `_unrecognised(2)` with `seq` deleted | `seq` | `am:353` |
    | `an-unknown-kind-with-seq-zero` | `_unrecognised(0)` (alone, as the only line) | `seq` | `am:353` |
    | `no-event`, `null-event`, `int-event`, `array`, `json-null` | the five raw texts of `am:368-377`, each with `"\n"` | — | `am:379` |

17. `test_read_passes_unknown_payload_keys_on_a_known_event_through` (`am:387`, moved).
18. `test_lines_end_only_at_a_newline` (added; pins B4 step 2), rows:
    - `crlf`: two known lines written with `\r\n` endings read back as `[0, 1]`; with a torn tail after them
      (`'{"seq": 3'`) and `ignore_torn_tail`, still `[0, 1]`.
    - `a-unicode-line-separator-in-a-string`: one known line written with `json.dumps(..., ensure_ascii=False)`
      whose payload is `{"note": "a b"}` reads back as one line with that payload.
    - `a-form-feed-before-a-line`: `_line(1, 0)`, then `"\x0c" + json.dumps(_line(2, 1)) + "\n"`: one line, not
      JSON (a form feed is no JSON whitespace), so `CorruptJournalError` holding `:2:` (cut by `str.splitlines`, the
      form feed would be a blank line of its own and the rest would read).
19. `test_a_journal_that_is_not_utf8_raises_a_decode_error` (added), 2 rows `in-a-middle-line` / `in-a-torn-tail`
    (`b"\xff\xfe"` written in the line; the second as the unterminated last line, read with `ignore_torn_tail`):
    `UnicodeDecodeError`, not a `JournalError`.

#### Existing tests, unchanged

Every other test of the suite stays as it is; `test_errors.py` gains row 8 and `test_store_layout.py` gains row 9
only.

### The test map

#### `docs/project/engine-test-map/test_journal.md` (new, 39 rows)

Format as `test_contention.md`: title `# Test map: \`am\` \`tests/store/test_journal.py\``, a `Source:` line (`am` at
`74cc2a0`, `tests/store/test_journal.py`, card `0a1acfbb`), `## Findings`, `## Where each name went`, `## Tests`
(columns `am test | verdict | unlit test | note`) with aliases `D` = `tests/modules/runstore/domain/test_journal.py`,
`A` = `tests/modules/runstore/adapters/test_journal_file.py`, `E` = `tests/modules/runstore/domain/test_errors.py`,
`L` = `tests/modules/runstore/domain/test_store_layout.py`, and an `## Added` list.

One row per `am` test function, its line number after the name, as the other maps write it (a parametrized function
is one row):

| `am` tests | verdict | `unlit` test |
|---|---|---|
| `:47` | reshaped | `D::test_the_event_kinds_are_the_ten_frozen_kinds`, `E::test_the_journal_errors_are_runtime_errors`; the `__module__` checks are held by the placement `xarch check` enforces |
| `:74`, `:91`, `:223`, `:229`, `:387` | moved | `D` rows 2, 3; `A` rows 11, 12, 17 |
| `:208` | reshaped | `A::test_constructing_a_journal_creates_and_reads_nothing` (the path through `StoreLayout`, `L` row 9) |
| `:238`, `:291`, `:297` | reshaped | rows of `A::test_a_missing_journal_raises_and_creates_nothing` |
| `:246`, `:283` | reshaped | rows of `A::test_a_line_that_is_not_json_is_corrupt_and_named` |
| `:256`, `:275`, `:398` | reshaped | a row each of `A` 14 and `A` 15 |
| `:267`, `:353`, `:379` | reshaped | rows of `A::test_a_line_that_is_no_valid_envelope_raises_a_validation_error` |
| `:327`, `:337` | reshaped | rows of `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds` |
| `:410` | reshaped | `D::test_ts_text_is_how_a_journal_line_writes_its_ts`, a table instead of a loop |
| `:104`, `:111`, `:144`, `:175` | left | source scans of `am`'s package (no re-export, imports only stdlib/pydantic/paths, no caller through the package, no private name read): `xarch check --strict` holds placement, imports and private names here, and `unlit` has no `store` package |
| `:451`, `:459`, `:494`, `:513`, `:522`, `:533`, `:542`, `:553`, `:609`, `:620`, `:630`, `:638`, `:646`, `:655` | left | `read_verbatim` and `UnimportableLineError`: code for `migrate`, not brought over (design l. 100-101) |

The table above groups rows for this spec only; the map names each test in full. Expected counts: Tests 39, Mapped 21,
Left 18, Added 7 (`D` 5, 6, 7; `E` 8; `L` 9, a row of an existing test; `A` 18, 19). The implementer recounts from
the finished table.

*Where each name went*: `EventKind`, `NODE_KINDS`, `JournalLine`, `ts_text`, `JOURNAL_NAME`, `_TS`, `_EVENT_KINDS`,
`_UnknownEventLine` → `unlit/modules/runstore/domain/journal.py`; the classification of `Journal._scan` →
`JournalLine.from_record`; the three errors → `domain/errors.py`; `paths.data_path() / "runs" / run_id /
JOURNAL_NAME` → `StoreLayout.journal_path`; `Journal` → `JournalFile` in `adapters/journal_file.py`, `readlines()` →
`LocalFiles.read_text` cut at `\n`; `tests/legacyhelpers.py`'s `journal_line` and `write_journal` → `_line` and
`_journal` in `A`; the `repo` fixture → `tmp_path / "data"` given to `StoreLayout`; the verbatim reader → not brought
over.

Findings:

1. No production code reads a journal file yet. `am` writes none any more (`am:store/journal.py:2-3`) and its only
   reader of one outside the tests is `migrate`'s `read_verbatim`, not brought over; `Journal` itself has no caller in
   `am:src`. `JournalFile` therefore has no port; the card that first uses it adds the port, and if no card does, the
   parent story decides whether it stays. Flagged for the maintainer.
2. The users of the envelope (`store/events.py`'s `journal_line` and `run_lines`, `store/replay.py`, `store/writer.py`,
   the read side of `cli.py`, `dispatch.py`'s `JournalError`) come with later cards; until then the frozen line is
   proved only by `D` and `A`. The milestone's outside proof (a recording's events loaded and the read commands
   compared, design l. 172) is what proves it against `am`'s real output. None, by design.
3. The classification of a decoded line moved from the reader to `JournalLine.from_record`, because an adapter may not
   import `pydantic`. Layout only: `A` rows 15 and 16 prove the reader's behaviour is `am`'s. None, by design.
4. The reader reads the file whole through `LocalFiles.read_text` and cuts it at `\n` only, which is what `am`'s
   `readlines()` does on a text-mode file (`A` row 18). None, by design.
5. Four source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
6. The fourteen `read_verbatim` tests are left: `migrate` is not brought over. None, by design.

#### `docs/project/engine-test-map/README.md`

- Milestone 2 table: add `| [test_journal.md](test_journal.md) | \`tests/store/test_journal.py\` | \`0a1acfbb\` | 39 |
  21 | 18 | 7 |` (the recounted numbers).
- Milestone 2 findings: a **test_journal.md** block with Findings 1-6, numbered on from 25, one line each with its
  link, in the style of the blocks above it.
- *Not yet brought over*, sources: drop `journal` from the milestone-2 `store/{...}.py` list; add `store/journal.py`'s
  verbatim reader (`_ENVELOPE_KEYS`, `VerbatimLine`, `VerbatimJournal`, `UnimportableLineError`, `_is_int`,
  `_verbatim`, `read_verbatim`) to the "not brought over" row; the sentence under the table adds that milestone 2
  brought over `store/journal.py` (all but its verbatim reader, which is not brought over).
- *Not yet brought over*, test files: drop `journal` from the milestone-2 `tests/store/test_{...}.py` list.
  `tests/legacyhelpers.py` stays in the "not brought over" row, with "(its `journal_line` and `write_journal` are
  reshaped in [test_journal.md](test_journal.md))".

### Hand-off to the planner

Suggested tasks, each ending with all three gates green; run `uv run xarch where` on each new path first:

1. The errors (B2) with T2, and `domain/journal.py` (B1) with T1, and `StoreLayout.journal_path` (B3) with T3.
2. `JournalFile` (B4) with T4.
3. The maps: `test_journal.md` and `README.md`.

Docstrings state contracts only; no `#` comments; lines within 140 characters (`ruff`). Check `xarch check --strict`
after each task: a domain or adapter file no test reaches is `weak`, and a method that only forwards is `weak` too, so
`JournalFile.read` holds the scan itself (or calls a private helper that does), not a bare call through.

#### Review focus candidates

1. A non-JSON line that ends in `\n`, or is not the last, is never skipped, even with `ignore_torn_tail` (T4 row 14,
   `a-terminated-bad-last-line-ignoring`, `a-bad-line-before-a-torn-tail`).
2. Lines are cut at `\n` only: a raw ` ` inside a JSON string does not split a line, and line numbers in
   `CorruptJournalError` match the file's (T4 row 18).
3. An unknown kind is skipped only with a positive `seq`; a `null`, number or missing `event` is never treated as
   unknown (T1 row 7, T4 row 16).
4. A missing journal creates no folder, the data folder included, with or without `ignore_torn_tail` (T4 rows 10,
   13).
5. `ts_text` writes `Z`, not `+00:00`, and no fraction on a whole second (T1 row 4): the frozen line's text.

### Out of scope

- `read_verbatim`, `VerbatimLine`, `VerbatimJournal`, `UnimportableLineError`, `migrate`, `export`,
  `store/legacy.py`: not brought over.
- `store/events.py` (`journal_line`, `run_lines`), `store/replay.py`, `store/writer.py`, the CLI's read side,
  `dispatch.py`, and any port for the reader or `bootstrap/` wiring of `JournalFile`: later cards of story S2 and
  beyond.
- Handing `JournalLine` or `EventKind` out through `contract/` or `domain/published.py`: the card whose other module
  first names them.
- Any change to the profile, `tests/scenario/`, `tests/architecture/test_rules.py`, `pyproject.toml`, `LocalFiles`,
  or the `am` checkout.

### Calls flagged for the maintainer

1. **`Journal` becomes `JournalFile`, an adapter with no port.** The domain file is `journal.py`; an adapter class of
   the same name in `adapters/journal.py` would read as the same thing. It takes `StoreLayout` and `LocalFiles`
   instead of reading `paths.data_path()`. Its behaviour is `am`'s.
2. **The decoded-line decision moves onto `JournalLine` as `from_record`.** Needed because `adapters/` may not import
   `pydantic` and no file reads another's private `_UnknownEventLine`; the reader's behaviour is unchanged.
3. **The errors live in `domain/errors.py`**, not beside the envelope, as the module's other errors do.
4. **The reader may have no user at all** (`test_journal.md` Finding 1): `am` writes no journal files and only
   `migrate` read them. It is brought over because the card names it; the parent story may drop it later.

## File map

| File | Task | What |
|---|---|---|
| `unlit/modules/runstore/domain/errors.py` | 1 | modify: add `JournalError`, `MissingJournalError`, `CorruptJournalError` |
| `unlit/modules/runstore/domain/journal.py` | 1 | create: `JOURNAL_NAME`, `EventKind`, `NODE_KINDS`, `_TS`, `_EVENT_KINDS`, `_UnknownEventLine`, `JournalLine` (`from_record`, `ts_text`) |
| `unlit/modules/runstore/domain/store_layout.py` | 1 | modify: add `journal_path` |
| `tests/modules/runstore/domain/test_journal.py` | 1 | create: T1 rows 1-7 |
| `tests/modules/runstore/domain/test_errors.py` | 1 | modify: T2 row 8 |
| `tests/modules/runstore/domain/test_store_layout.py` | 1 | modify: T3 row 9 |
| `unlit/modules/runstore/adapters/journal_file.py` | 2 | create: `JournalFile` |
| `tests/modules/runstore/adapters/test_journal_file.py` | 2 | create: T4 rows 10-19 and Review Focus 1-3, 5 |
| `docs/project/engine-test-map/test_journal.md` | 3 | create: the map |
| `docs/project/engine-test-map/README.md` | 3 | modify: row, findings 25-31, *Not yet brought over* |

---

### Task 1: The envelope, its kinds, the errors and the journal's path (domain)

**Files:**
- Create: `unlit/modules/runstore/domain/journal.py`
- Modify: `unlit/modules/runstore/domain/errors.py` (append after `StoreBusyError`, end of file)
- Modify: `unlit/modules/runstore/domain/store_layout.py:1-24` (an import; a method after `run_path`)
- Create: `tests/modules/runstore/domain/test_journal.py`
- Modify: `tests/modules/runstore/domain/test_errors.py:3` (the import) and end of file
- Modify: `tests/modules/runstore/domain/test_store_layout.py:14` (one row after the `run_path` row)

**Interfaces:**
- Consumes: nothing new.
- Produces (Task 2 relies on these exact names):
  - `unlit.modules.runstore.domain.journal`: `JOURNAL_NAME: str = "journal.jsonl"`, `EventKind` (a `Literal` of ten
    strings), `NODE_KINDS: frozenset[str]`, `class JournalLine(pydantic.BaseModel)` with fields `seq: int`,
    `ts: datetime`, `run_id: str`, `event: EventKind`, `story: str | None`, `card: str | None`, `phase: str | None`,
    `attempt: int | None`, `payload: dict[str, Any]`; `JournalLine.from_record(record: object) -> JournalLine | None`
    (classmethod; raises `pydantic.ValidationError`); `JournalLine.ts_text(ts: datetime) -> str` (staticmethod).
  - `unlit.modules.runstore.domain.errors`: `JournalError(RuntimeError)`, `MissingJournalError(JournalError)`,
    `CorruptJournalError(JournalError)`, each with no `__init__` of its own (built from one message string).
  - `StoreLayout.journal_path(self, run_id: str) -> Path` = `self.run_path(run_id) / JOURNAL_NAME`.

- [ ] **Step 1: Check the placement of the new files**

Run: `uv run xarch where unlit/modules/runstore/domain/journal.py && uv run xarch where tests/modules/runstore/domain/test_journal.py`
Expected: `part: domain/ in module 'runstore'`, `libraries: pydantic`; the test `kind: test, unit tier`.

- [ ] **Step 2: Write the failing domain tests**

Create `tests/modules/runstore/domain/test_journal.py` with exactly:

```python
from datetime import UTC, datetime, timedelta, timezone
from typing import get_args

import pytest
from pydantic import ValidationError

from unlit.modules.runstore.domain.journal import JOURNAL_NAME, NODE_KINDS, EventKind, JournalLine

RUN_ID = "run-2026-09-23-01"
TS = datetime(2026, 10, 7, 12, 0, tzinfo=UTC)
LEASE_AND_CONTROL_KINDS = ["control_requested", "control_handled", "lease_acquired", "lease_taken_over", "claim_conflict"]


def _record(seq: int = 1, event: str = "run_upsert", **changes: object) -> dict:
    record: dict = {"seq": seq, "ts": "2026-09-23T10:00:00+00:00", "run_id": RUN_ID, "event": event,
                    "story": None, "card": None, "phase": None, "attempt": None, "payload": {}}
    record.update(changes)
    return record


def _without(record: dict, key: str) -> dict:
    return {name: value for name, value in record.items() if name != key}


def test_the_event_kinds_are_the_ten_frozen_kinds():
    assert (set(get_args(EventKind)), JOURNAL_NAME) == (
        {"run_upsert", "story_upsert", "subtask_upsert", "phase_upsert", "attempt_upsert",
         "control_requested", "control_handled", "lease_acquired", "lease_taken_over", "claim_conflict"},
        "journal.jsonl",
    )


def test_node_kinds_are_the_five_tree_upserts():
    assert NODE_KINDS == frozenset({"run_upsert", "story_upsert", "subtask_upsert", "phase_upsert", "attempt_upsert"})
    assert NODE_KINDS <= set(get_args(EventKind))


@pytest.mark.parametrize("kind", [pytest.param(kind, id=kind) for kind in LEASE_AND_CONTROL_KINDS])
def test_a_journal_line_of_a_lease_or_control_kind_validates_and_is_no_node_kind(kind):
    line = JournalLine(seq=1, ts=TS, run_id=RUN_ID, event=kind, payload={"token": "t1"})
    assert (line.event, kind in NODE_KINDS) == (kind, False)


@pytest.mark.parametrize("ts, text", [
    pytest.param(datetime(2026, 10, 7, 5, 48, 8, 123456, tzinfo=UTC), "2026-10-07T05:48:08.123456Z", id="with-a-fraction"),
    pytest.param(datetime(2026, 10, 7, 5, 48, 8, tzinfo=UTC), "2026-10-07T05:48:08Z", id="a-whole-second"),
    pytest.param(datetime(2026, 10, 7, 7, 48, 8, tzinfo=timezone(timedelta(hours=2))), "2026-10-07T07:48:08+02:00",
                 id="another-offset-is-kept-not-turned-to-utc"),
])
def test_ts_text_is_how_a_journal_line_writes_its_ts(ts, text):
    line = JournalLine(seq=1, ts=ts, run_id=RUN_ID, event="run_upsert")
    assert JournalLine.ts_text(ts) == text == line.model_dump(mode="json")["ts"]
    assert JournalLine(seq=1, ts=text, run_id=RUN_ID, event="run_upsert") == line


@pytest.mark.parametrize("record, needle", [
    pytest.param(_record(operator="someone"), "operator", id="unknown-key"),
    pytest.param(_record(seq=0), "seq", id="seq-zero"),
    pytest.param(_record(seq=-1), "seq", id="seq-negative"),
    pytest.param(_record(run_id=""), "run_id", id="empty-run-id"),
    pytest.param(_record(event="future_upsert"), "event", id="unknown-kind"),
    pytest.param(_without(_record(), "ts"), "ts", id="no-ts"),
])
def test_a_journal_line_refuses_a_bad_envelope(record, needle):
    with pytest.raises(ValidationError, match=needle):
        JournalLine.model_validate(record)


@pytest.mark.parametrize("record, expected", [
    pytest.param(_record(payload={"i": 0}), JournalLine.model_validate(_record(payload={"i": 0})), id="known"),
    pytest.param(_record(seq=2, event="future_upsert"), None, id="unknown-kind"),
    pytest.param(_record(seq=2, event="future_upsert", ts="not a timestamp", story=123, attempt="first", operator="someone"),
                 None, id="unknown-kind-with-anything-else"),
])
def test_from_record_keeps_a_known_line_and_skips_an_unknown_kind(record, expected):
    assert JournalLine.from_record(record) == expected


@pytest.mark.parametrize("record, needle", [
    pytest.param(_without(_record(event="future_upsert"), "seq"), "seq", id="unknown-kind-without-seq"),
    pytest.param(_record(seq=0, event="future_upsert"), "seq", id="unknown-kind-seq-zero"),
    pytest.param(_record(operator="someone"), "operator", id="unknown-envelope-key-on-a-known-kind"),
    pytest.param(_without(_record(), "event"), "event", id="no-event"),
    pytest.param(_record(event=None), "event", id="null-event"),
    pytest.param(_record(event=5), "event", id="int-event"),
    pytest.param(["future_upsert"], "JournalLine", id="array"),
    pytest.param(None, "JournalLine", id="json-null"),
    pytest.param("run_upsert", "JournalLine", id="a-string"),
])
def test_from_record_refuses_what_it_cannot_skip(record, needle):
    with pytest.raises(ValidationError, match=needle):
        JournalLine.from_record(record)
```

In `tests/modules/runstore/domain/test_errors.py`, replace the import line

```python
from unlit.modules.runstore.domain.errors import StoreBusyError, StoreSchemaError
```

with

```python
from unlit.modules.runstore.domain.errors import (
    CorruptJournalError,
    JournalError,
    MissingJournalError,
    StoreBusyError,
    StoreSchemaError,
)
```

and append at the end of the file:

```python


def test_the_journal_errors_are_runtime_errors():
    assert (issubclass(JournalError, RuntimeError), issubclass(MissingJournalError, JournalError),
            issubclass(CorruptJournalError, JournalError)) == (True, True, True)
```

In `tests/modules/runstore/domain/test_store_layout.py`, in the table of
`test_the_store_files_are_named_under_the_data_folder`, insert after the row whose id is
`"a run is the run tree's folder named by its id"`:

```python
    pytest.param(LAYOUT.journal_path("run-abc"), Path("/d/runs/run-abc/journal.jsonl"),
                 id="the journal is journal.jsonl in the run's folder"),
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain`
Expected: collection errors — `ModuleNotFoundError: No module named 'unlit.modules.runstore.domain.journal'`,
`ImportError: cannot import name 'CorruptJournalError'`, and `AttributeError: 'StoreLayout' object has no attribute
'journal_path'`.

- [ ] **Step 4: Add the three errors**

Append to `unlit/modules/runstore/domain/errors.py`, after `StoreBusyError`:

```python


class JournalError(RuntimeError):
    """The journal could not be read as an append-only log of this run."""


class MissingJournalError(JournalError):
    """There is no journal file for this run: a missing run, not an empty one."""


class CorruptJournalError(JournalError):
    """A journal line is not JSON. Names the file and the 1-based line number."""
```

- [ ] **Step 5: Write the domain file**

Create `unlit/modules/runstore/domain/journal.py` with exactly:

```python
from datetime import datetime
from typing import Any, Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

JOURNAL_NAME = "journal.jsonl"
"""The file name of a run's journal in the run's folder."""

EventKind = Literal[
    "run_upsert",
    "story_upsert",
    "subtask_upsert",
    "phase_upsert",
    "attempt_upsert",
    "control_requested",
    "control_handled",
    "lease_acquired",
    "lease_taken_over",
    "claim_conflict",
]
"""Every kind of event a run records. The five `*_upsert`s (`NODE_KINDS`) each record one node of the run tree: a status
transition is the same node recorded again with a new status. The other five record lease and control facts in the
`events` table only: no tree reader folds them, and none is ever written to a journal file."""

NODE_KINDS: frozenset[str] = frozenset({"run_upsert", "story_upsert", "subtask_upsert", "phase_upsert", "attempt_upsert"})
"""The event kinds that upsert one node of the run tree: the only events `replay` folds. Other kinds may be recorded for
a run; no tree reader reads them."""

_TS: TypeAdapter[datetime] = TypeAdapter(datetime)

_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))


class _UnknownEventLine(BaseModel):
    """What a line with an unrecognised `event` must still carry: its `seq`.

    A newer `unlit` may have journalled an event kind this version's `EventKind` does not list. Such a line is skipped,
    but only one that still carries a positive `seq`: a line with no usable `seq` is an error whatever its event. Every
    other field belongs to a schema this version does not know and is ignored.
    """

    model_config = ConfigDict(extra="ignore")

    seq: int = Field(gt=0)


class JournalLine(BaseModel):
    """The envelope around one journalled event.

    `extra="forbid"` for the same reason the run records use it: an envelope from an older schema must fail loudly
    rather than lose a coordinate.
    """

    model_config = ConfigDict(extra="forbid")

    seq: int = Field(gt=0)
    ts: datetime
    run_id: str = Field(min_length=1)
    event: EventKind
    story: str | None = None
    card: str | None = None
    phase: str | None = None
    attempt: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_record(cls, record: object) -> "JournalLine | None":
        """One decoded JSON value read as a journal line: `None` for a line whose `event` is a string outside
        `EventKind`, which must still carry a positive `seq` and whose every other field is ignored; any other value
        validated as a `JournalLine`, so a missing or non-string `event`, a non-object value, or an unknown envelope
        key on a known event raises `pydantic.ValidationError`."""
        if isinstance(record, dict) and isinstance(record.get("event"), str) and record["event"] not in _EVENT_KINDS:
            _UnknownEventLine.model_validate(record)
            return None
        return cls.model_validate(record)

    @staticmethod
    def ts_text(ts: datetime) -> str:
        """`ts` as a `JournalLine` writes it in JSON mode, e.g. `2026-10-07T05:48:08.123456Z`, a whole second with no
        fraction; a `JournalLine` reads it back to `ts`."""
        return _TS.dump_python(ts, mode="json")
```

`from_record` is `am:154-163` with the reader's bookkeeping left out: it validates an unknown-kind line as
`_UnknownEventLine` only to raise on a missing or non-positive `seq`, then returns `None`.

- [ ] **Step 6: Add `journal_path` to `StoreLayout`**

In `unlit/modules/runstore/domain/store_layout.py`, after `from pathlib import Path` add a blank line and

```python
from unlit.modules.runstore.domain.journal import JOURNAL_NAME
```

and after the `run_path` method add:

```python

    def journal_path(self, run_id: str) -> Path:
        """The journal file of the run `run_id`, `journal.jsonl` in the run's folder."""
        return self.run_path(run_id) / JOURNAL_NAME
```

- [ ] **Step 7: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain`
Expected: all pass (the new file has 28 test items: 1 + 1 + 5 + 3 + 6 + 3 + 9).

- [ ] **Step 8: Run the three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch` prints `OK: no violations` and no `strict:` findings.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runstore/domain/journal.py unlit/modules/runstore/domain/errors.py \
  unlit/modules/runstore/domain/store_layout.py tests/modules/runstore/domain/test_journal.py \
  tests/modules/runstore/domain/test_errors.py tests/modules/runstore/domain/test_store_layout.py
git commit -m "runstore: the journal line, its event kinds and errors, and the journal's path (0a1acfbb)"
```

---

### Task 2: `JournalFile`, the journal file reader (adapter)

**Files:**
- Create: `unlit/modules/runstore/adapters/journal_file.py`
- Create: `tests/modules/runstore/adapters/test_journal_file.py`

**Interfaces:**
- Consumes (from Task 1): `JournalLine`, `JournalLine.from_record(record: object) -> JournalLine | None`,
  `MissingJournalError`, `CorruptJournalError`, `StoreLayout.journal_path(run_id: str) -> Path`; and the existing
  `unlit.infra.files.LocalFiles.read_text(path: Path) -> str | None` (UTF-8, text mode so `\r\n` and `\r` read as
  `\n`; `None` only for a missing file; any other `OSError` or a `UnicodeDecodeError` raises).
- Produces: `class JournalFile` with `__init__(self, layout: StoreLayout, files: LocalFiles, run_id: str) -> None`,
  public attributes `run_id: str` and `path: Path`, and `read(self, *, ignore_torn_tail: bool = False) ->
  list[JournalLine]`. No later task in this card uses it; no port.

- [ ] **Step 1: Check the placement of the new files**

Run: `uv run xarch where unlit/modules/runstore/adapters/journal_file.py && uv run xarch where tests/modules/runstore/adapters/test_journal_file.py`
Expected: `part: adapters/ in module 'runstore'` (libraries `sqlmodel, pygents, grafo`: no `pydantic`); the test
`kind: test, unit tier`.

- [ ] **Step 2: Write the failing adapter tests**

Create `tests/modules/runstore/adapters/test_journal_file.py` with exactly:

```python
import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from unlit.infra.files import LocalFiles
from unlit.modules.runstore.adapters.journal_file import JournalFile
from unlit.modules.runstore.domain.errors import CorruptJournalError, MissingJournalError
from unlit.modules.runstore.domain.store_layout import StoreLayout

RUN_ID = "run-2026-09-23-01"
LINE_TS = "2026-09-23T10:00:00+00:00"


def _line(seq: int, i: object) -> dict:
    return {"seq": seq, "ts": LINE_TS, "run_id": RUN_ID, "event": "run_upsert",
            "story": None, "card": None, "phase": None, "attempt": None, "payload": {"i": i}}


def _unrecognised(seq: int, **extra: object) -> dict:
    record: dict = {"seq": seq, "ts": "2026-10-02T10:00:00+00:00", "run_id": RUN_ID, "event": "future_upsert",
                    "payload": {"anything": "at all"}}
    record.update(extra)
    return record


def _without(record: dict, key: str) -> dict:
    return {name: value for name, value in record.items() if name != key}


def _reader(data: Path, run_id: str = RUN_ID) -> JournalFile:
    return JournalFile(StoreLayout(data), LocalFiles(), run_id)


def _write(data: Path, content: bytes, run_id: str = RUN_ID) -> JournalFile:
    reader = _reader(data, run_id)
    reader.path.parent.mkdir(parents=True, exist_ok=True)
    reader.path.write_bytes(content)
    return reader


def _journal(data: Path, *records: dict, tail: str = "", run_id: str = RUN_ID) -> JournalFile:
    text = "".join(json.dumps(record, sort_keys=True) + "\n" for record in records)
    return _write(data, (text + tail).encode("utf-8"), run_id)


def _read(reader: JournalFile, ignore_torn_tail: bool = False) -> tuple[list[object], list[int], set[str]]:
    lines = reader.read(ignore_torn_tail=ignore_torn_tail)
    return [line.payload["i"] for line in lines], [line.seq for line in lines], {line.event for line in lines}


def test_constructing_a_journal_creates_and_reads_nothing(tmp_path: Path):
    data = tmp_path / "data"
    journal = _reader(data, "never-ran")
    assert (journal.run_id, journal.path, data.exists()) == ("never-ran", StoreLayout(data).journal_path("never-ran"), False)
    corrupt = _journal(data, _line(1, 0), tail="this is not json\n")
    with pytest.raises(CorruptJournalError, match=re.escape(f"{corrupt.path}:2:")):
        corrupt.read()


@pytest.mark.parametrize("tail", [
    pytest.param("\n\n", id="only-blank-lines"),
    pytest.param(" \t\n\n  ", id="only-whitespace-and-an-unterminated-blank"),
    pytest.param("", id="an-empty-file"),
])
def test_a_journal_of_only_blank_lines_reads_as_empty(tmp_path: Path, tail):
    assert _journal(tmp_path / "data", tail=tail).read() == []


def test_read_returns_lines_in_seq_order_not_file_order(tmp_path: Path):
    journal = _journal(tmp_path / "data", _line(1, 1), _line(3, 3), _line(2, 2))
    assert _read(journal) == ([1, 2, 3], [1, 2, 3], {"run_upsert"})


def test_lines_with_the_same_seq_keep_their_file_order(tmp_path: Path):
    journal = _journal(tmp_path / "data", _line(2, "b"), _line(1, "a"), _line(2, "c"))
    assert _read(journal) == (["a", "b", "c"], [1, 2, 2], {"run_upsert"})


def test_a_folder_in_the_journal_place_raises_its_os_error(tmp_path: Path):
    journal = _reader(tmp_path / "data")
    journal.path.mkdir(parents=True)
    with pytest.raises(IsADirectoryError):
        journal.read()


@pytest.mark.parametrize("ignore_torn_tail", [
    pytest.param(False, id="default"),
    pytest.param(True, id="ignore-torn-tail"),
])
def test_a_missing_journal_raises_and_creates_nothing(tmp_path: Path, ignore_torn_tail):
    data = tmp_path / "data"
    journal = _reader(data, "run-never-started")
    with pytest.raises(MissingJournalError) as raised:
        journal.read(ignore_torn_tail=ignore_torn_tail)
    assert ("'run-never-started'" in str(raised.value), str(journal.path) in str(raised.value), data.exists()) == (
        True, True, False)


@pytest.mark.parametrize("records, tail, ignore_torn_tail, marker", [
    pytest.param([_line(1, 0)], "this is not json\n", False, ":2:", id="a-bad-line"),
    pytest.param([_line(1, 0)], '\n{"seq": 2, "run_id": "run-2026\n', False, ":3:", id="a-truncated-terminated-final-line"),
    pytest.param([_line(1, 0)], '{"seq": 2, "run_id"', False, ":2:", id="a-torn-tail-not-ignored"),
    pytest.param([_line(1, 0)], 'this is not json\n{"seq": 3', True, ":2:", id="a-bad-line-before-a-torn-tail"),
    pytest.param([_line(1, 0), _unrecognised(2)], '{"seq": 3, "run_id"', False, ":3:", id="a-torn-tail-after-an-unknown-kind"),
    pytest.param([_line(1, 0)], "this is not json\n", True, ":2:", id="a-terminated-bad-last-line-ignoring"),
])
def test_a_line_that_is_not_json_is_corrupt_and_named(tmp_path: Path, records, tail, ignore_torn_tail, marker):
    journal = _journal(tmp_path / "data", *records, tail=tail)
    with pytest.raises(CorruptJournalError) as raised:
        journal.read(ignore_torn_tail=ignore_torn_tail)
    assert (str(journal.path) in str(raised.value), marker in str(raised.value), type(raised.value.__cause__)) == (
        True, True, json.JSONDecodeError)


@pytest.mark.parametrize("records, tail, ignore_torn_tail, expected", [
    pytest.param([_line(1, 0)], "\n", False, ([0], [1]), id="a-blank-final-line"),
    pytest.param([_line(1, 0)], '{"seq": 2, "run_id"', True, ([0], [1]), id="a-torn-tail-ignored"),
    pytest.param([_line(1, 0), _unrecognised(2), _line(3, 2)], "", False, ([0, 2], [1, 3]), id="an-unknown-kind"),
    pytest.param([_line(1, 0), _unrecognised(2, operator="someone", ts="not a timestamp", story=123, attempt="first",
                                             payload={"nested": [1, {"x": None}], "status": "whatever"})],
                 "", False, ([0], [1]), id="an-unknown-kind-with-anything-else"),
    pytest.param([_line(1, 0), _unrecognised(2)], '{"seq": 3, "run_id"', True, ([0], [1]), id="a-torn-tail-and-an-unknown-kind"),
])
def test_read_skips_blank_lines_torn_tails_and_unknown_kinds(tmp_path: Path, records, tail, ignore_torn_tail, expected):
    assert _read(_journal(tmp_path / "data", *records, tail=tail), ignore_torn_tail) == (*expected, {"run_upsert"})


@pytest.mark.parametrize("records, tail, needle", [
    pytest.param([_line(1, 0), {**_line(2, 1), "operator": "someone"}], "", "operator", id="an-unknown-envelope-key"),
    pytest.param([_line(1, 0), _without(_unrecognised(2), "seq")], "", "seq", id="an-unknown-kind-without-seq"),
    pytest.param([_unrecognised(0)], "", "seq", id="an-unknown-kind-with-seq-zero"),
    pytest.param([_line(1, 0)], '{"seq": 2, "ts": "2026-10-02T10:00:00+00:00", "run_id": "r", "payload": {}}\n', "event",
                 id="no-event"),
    pytest.param([_line(1, 0)], '{"seq": 2, "ts": "2026-10-02T10:00:00+00:00", "run_id": "r", "event": null, "payload": {}}\n',
                 "event", id="null-event"),
    pytest.param([_line(1, 0)], '{"seq": 2, "ts": "2026-10-02T10:00:00+00:00", "run_id": "r", "event": 5, "payload": {}}\n',
                 "event", id="int-event"),
    pytest.param([_line(1, 0)], '["future_upsert"]\n', "JournalLine", id="array"),
    pytest.param([_line(1, 0)], "null\n", "JournalLine", id="json-null"),
])
@pytest.mark.parametrize("ignore_torn_tail", [
    pytest.param(False, id="default"),
    pytest.param(True, id="ignore-torn-tail"),
])
def test_a_line_that_is_no_valid_envelope_raises_a_validation_error(tmp_path: Path, records, tail, needle, ignore_torn_tail):
    journal = _journal(tmp_path / "data", *records, tail=tail)
    with pytest.raises(ValidationError, match=needle):
        journal.read(ignore_torn_tail=ignore_torn_tail)


def test_read_passes_unknown_payload_keys_on_a_known_event_through(tmp_path: Path):
    journal = _journal(tmp_path / "data", _line(1, 0), {**_line(2, 1), "payload": {"i": 1, "future_key": {"deep": True}}})
    assert journal.read()[1].payload == {"i": 1, "future_key": {"deep": True}}


def _crlf(data: Path, tail: str) -> JournalFile:
    text = "".join(json.dumps(_line(seq, seq - 1), sort_keys=True) + "\r\n" for seq in (1, 2))
    return _write(data, (text + tail).encode("utf-8"))


def _separator_in_a_string(data: Path) -> JournalFile:
    record = {**_line(1, 0), "payload": {"note": "a\u2028b"}}
    return _write(data, (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8"))


@pytest.mark.parametrize("build, ignore_torn_tail, expected", [
    pytest.param(lambda data: _crlf(data, ""), False, [{"i": 0}, {"i": 1}], id="crlf"),
    pytest.param(lambda data: _crlf(data, '{"seq": 3'), True, [{"i": 0}, {"i": 1}], id="crlf-with-a-torn-tail"),
    pytest.param(_separator_in_a_string, False, [{"note": "a\u2028b"}], id="a-unicode-line-separator-in-a-string"),
])
def test_lines_end_only_at_a_newline(tmp_path: Path, build, ignore_torn_tail, expected):
    lines = build(tmp_path / "data").read(ignore_torn_tail=ignore_torn_tail)
    assert [line.payload for line in lines] == expected


def test_a_form_feed_does_not_end_a_line(tmp_path: Path):
    tail = "\x0c" + json.dumps(_line(2, 1)) + "\n"
    with pytest.raises(CorruptJournalError, match=":2:"):
        _journal(tmp_path / "data", _line(1, 0), tail=tail).read()


def _encoded(*records: dict) -> bytes:
    return "".join(json.dumps(record) + "\n" for record in records).encode("utf-8")


@pytest.mark.parametrize("content, ignore_torn_tail", [
    pytest.param(_encoded(_line(1, 0)) + b'{"seq": 2, "note": "\xff\xfe"}\n' + _encoded(_line(3, 2)), False, id="in-a-middle-line"),
    pytest.param(_encoded(_line(1, 0)) + b'{"seq": 2, "note": "\xff\xfe', True, id="in-a-torn-tail"),
])
def test_a_journal_that_is_not_utf8_raises_a_decode_error(tmp_path: Path, content, ignore_torn_tail):
    journal = _write(tmp_path / "data", content)
    with pytest.raises(UnicodeDecodeError):
        journal.read(ignore_torn_tail=ignore_torn_tail)
```

`_journal` is `am:tests/legacyhelpers.py:382`'s `write_journal` (one `json.dumps(record, sort_keys=True)` and `\n`
per record, then `tail`, as UTF-8 bytes); `_line` is its `journal_line` (`:360`) for `RUN_ID`.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_journal_file.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.journal_file'`.

- [ ] **Step 4: Write the adapter**

Create `unlit/modules/runstore/adapters/journal_file.py` with exactly:

```python
import json

from unlit.infra.files import LocalFiles
from unlit.modules.runstore.domain.errors import CorruptJournalError, MissingJournalError
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.store_layout import StoreLayout


class JournalFile:
    """A reader of one run's journal file, `runs/<run_id>/journal.jsonl` under the layout's data folder, as an older
    `unlit` wrote it. The file is read, never changed.

    Constructing one creates nothing and reads nothing, so a missing, torn or corrupt file raises only from `read`.

    A line whose `event` is a string this version's `EventKind` does not list is skipped; it must still carry a positive
    `seq`, and everything else on it is ignored. Any other line is validated strictly as a `JournalLine`, so a missing or
    non-string `event`, a non-object line, or an unknown envelope key on a known event raises `pydantic.ValidationError`.
    Blank lines are skipped: a crash between the write and the flush could leave one. Anything else that is not JSON is
    an error naming the line. With `ignore_torn_tail`, a final line that is not JSON and has no trailing newline, an
    append cut short, is skipped; a non-JSON line that is newline-terminated, or that is not the last, is still
    `CorruptJournalError`. A line ends only at a newline.
    """

    def __init__(self, layout: StoreLayout, files: LocalFiles, run_id: str) -> None:
        self.run_id = run_id
        self.path = layout.journal_path(run_id)
        self._files = files

    def read(self, *, ignore_torn_tail: bool = False) -> list[JournalLine]:
        """Every line whose event this version knows, validated, in `seq` order.

        No file raises `MissingJournalError`; bytes that are not UTF-8 raise `UnicodeDecodeError`. Lines end at `\\n`
        only and are numbered from 1; a blank one is skipped. A line that is not JSON raises `CorruptJournalError`
        naming `path:number:`, unless `ignore_torn_tail` is set and it is the last line with no `\\n`, which is skipped.
        A line whose `event` is an unknown string is skipped; any other invalid line raises `pydantic.ValidationError`.
        Unknown keys inside a known line's `payload` pass through untouched.
        """
        text = self._files.read_text(self.path)
        if text is None:
            raise MissingJournalError(f"no journal for run {self.run_id!r} at {self.path}")
        pieces = text.split("\n")
        texts = [piece + "\n" for piece in pieces[:-1]]
        if pieces[-1]:
            texts.append(pieces[-1])
        lines: list[JournalLine] = []
        for number, piece in enumerate(texts, start=1):
            line = self._decoded(piece, number, torn=ignore_torn_tail and number == len(texts) and not piece.endswith("\n"))
            if line is not None:
                lines.append(line)
        return sorted(lines, key=lambda line: line.seq)

    def _decoded(self, piece: str, number: int, *, torn: bool) -> JournalLine | None:
        if not piece.strip():
            return None
        try:
            record = json.loads(piece)
        except json.JSONDecodeError as error:
            if torn:
                return None
            raise CorruptJournalError(f"{self.path}:{number}: line is not JSON: {error}") from error
        return JournalLine.from_record(record)
```

The lines are cut with `text.split("\n")`, never `str.splitlines`, which also cuts at `\x0c`, `\x1c`, `\x85` and
` `; `am`'s `readlines()` on a text-mode file cuts at `\n` only. The adapter imports no `pydantic`: a
`ValidationError` from `from_record` passes through unwrapped.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/adapters/test_journal_file.py`
Expected: all pass (43 items).

- [ ] **Step 6: Prove the newline rows catch `splitlines`**

Temporarily replace the four lines from `pieces = text.split("\n")` to `texts.append(pieces[-1])` in `read` with
`texts = text.splitlines(keepends=True)` and run the same command.
Expected: exactly `test_lines_end_only_at_a_newline[a-unicode-line-separator-in-a-string]` and
`test_a_form_feed_does_not_end_a_line` fail. Then restore the four lines exactly as in Step 4 (`git diff` on the file
shows nothing against what Step 4 wrote) and re-run: all pass.

- [ ] **Step 7: Run the three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch` prints `OK: no violations` and no `strict:` findings (`journal_file.py` is reached by its
unit test, so no `guards.dead-code.untested`).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runstore/adapters/journal_file.py tests/modules/runstore/adapters/test_journal_file.py
git commit -m "runstore: JournalFile, the journal file reader, through StoreLayout and LocalFiles (0a1acfbb)"
```

---

### Task 3: The test map

**Files:**
- Create: `docs/project/engine-test-map/test_journal.md`
- Modify: `docs/project/engine-test-map/README.md` (the milestone-2 table, the milestone-2 findings after item 24,
  the *Not yet brought over* tables and the sentence under the source table)

**Interfaces:**
- Consumes: the test names of Tasks 1 and 2, exactly as written there.
- Produces: nothing code uses.

- [ ] **Step 1: Check the test names the map will cite exist**

Run: `timeout 300 uv run pytest -q --collect-only tests/modules/runstore/domain/test_journal.py tests/modules/runstore/adapters/test_journal_file.py tests/modules/runstore/domain/test_errors.py tests/modules/runstore/domain/test_store_layout.py | grep -c "::"`
Expected: a count greater than 0, and every function named in Step 2's table appears in
`uv run pytest -q --collect-only <same files>`.

- [ ] **Step 2: Write `docs/project/engine-test-map/test_journal.md`**

Create it with exactly:

````markdown
# Test map: `am` `tests/store/test_journal.py`

Source: `am` at `74cc2a0`, `tests/store/test_journal.py`. Card `0a1acfbb`.

## Findings

1. No production code reads a journal file yet. `am` writes none any more (`am:store/journal.py:2-3`) and its only
   reader of one outside the tests is `migrate`'s `read_verbatim`, not brought over; `Journal` itself has no caller in
   `am:src`. `JournalFile` therefore has no port; the card that first uses it adds the port, and if no card does, the
   parent story decides whether it stays. Flagged for the maintainer.
2. The users of the envelope (`store/events.py`'s `journal_line` and `run_lines`, `store/replay.py`,
   `store/writer.py`, the read side of `cli.py`, `dispatch.py`'s `JournalError`) come with later cards; until then the
   frozen line is proved only by `D` and `A`. The milestone's outside proof (a recording's events loaded and the read
   commands compared, design l. 172) is what proves it against `am`'s real output. None, by design.
3. The classification of a decoded line moved from the reader to `JournalLine.from_record`, because an adapter may not
   import `pydantic`. Layout only: `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds` and
   `A::test_a_line_that_is_no_valid_envelope_raises_a_validation_error` prove the reader's behaviour is `am`'s. None,
   by design.
4. The reader reads the file whole through `LocalFiles.read_text` and cuts it at `\n` only, which is what `am`'s
   `readlines()` does on a text-mode file (`A::test_lines_end_only_at_a_newline`,
   `A::test_a_form_feed_does_not_end_a_line`). None, by design.
5. Four source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
6. The fourteen `read_verbatim` tests are left: `migrate` is not brought over (design l. 100-101). None, by design.
7. `ts_text` is `JournalLine.ts_text`, a static method, not a module function: the profile's `domain/` holds no
   top-level function (`parts.domain.holds`). Its argument, return and text are unchanged
   (`D::test_ts_text_is_how_a_journal_line_writes_its_ts`). None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `EventKind`, `NODE_KINDS`, `JournalLine`, `JOURNAL_NAME`, `_TS`, `_EVENT_KINDS`, `_UnknownEventLine` | `unlit/modules/runstore/domain/journal.py` |
| `ts_text` | `JournalLine.ts_text`, a static method in the same file (Finding 7) |
| the classification step of `Journal._scan` (`am:154-163`) | `JournalLine.from_record` (Finding 3) |
| `JournalError`, `MissingJournalError`, `CorruptJournalError` | `unlit/modules/runstore/domain/errors.py` |
| `paths.data_path() / "runs" / run_id / JOURNAL_NAME` | `StoreLayout.journal_path(run_id)` |
| `Journal` | `JournalFile(layout, files, run_id)` in `unlit/modules/runstore/adapters/journal_file.py` |
| `Journal._scan`'s `readlines()` | `LocalFiles.read_text`, cut at `\n` (Finding 4) |
| `tests/legacyhelpers.py`: `journal_line`, `write_journal` | `_line` and `_journal` in `A` |
| the `repo` fixture | `tmp_path / "data"` given to `StoreLayout` |
| `_ENVELOPE_KEYS`, `VerbatimLine`, `VerbatimJournal`, `UnimportableLineError`, `_is_int`, `_verbatim`, `read_verbatim` | not brought over (design l. 100-101) |

## Tests

`D` is `tests/modules/runstore/domain/test_journal.py`, `A` is `tests/modules/runstore/adapters/test_journal_file.py`,
`E` is `tests/modules/runstore/domain/test_errors.py`, `L` is `tests/modules/runstore/domain/test_store_layout.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_journal_is_a_leaf_module_of_the_store_package:47` | reshaped | `D::test_the_event_kinds_are_the_ten_frozen_kinds`, `E::test_the_journal_errors_are_runtime_errors` | the `__module__` checks are held by the placement `xarch check` enforces |
| `test_node_kinds_are_the_five_tree_upserts:74` | moved | `D::test_node_kinds_are_the_five_tree_upserts` | |
| `test_a_journal_line_of_a_lease_or_control_kind_validates_and_is_no_node_kind:91` | moved | `D::test_a_journal_line_of_a_lease_or_control_kind_validates_and_is_no_node_kind` | five rows |
| `test_the_store_package_does_not_re_export_journal_names:104` | left | | a source scan of `am`'s package; `unlit` has no `store` package, and `xarch check --strict` holds placement |
| `test_journal_imports_only_the_stdlib_pydantic_and_paths:111` | left | | a source scan; `xarch check --strict` holds each part's imports and libraries |
| `test_no_caller_reaches_a_journal_name_through_the_store_package:144` | left | | a source scan; `unlit` has no `store` package |
| `test_no_source_module_reads_a_private_journal_name:175` | left | | a source scan; `xarch check --strict` refuses a private name read across files |
| `test_constructing_a_journal_creates_and_reads_nothing:208` | reshaped | `A::test_constructing_a_journal_creates_and_reads_nothing` | the path through `StoreLayout`, also `L::test_the_store_files_are_named_under_the_data_folder[the journal is journal.jsonl in the run's folder]` |
| `test_a_journal_of_only_blank_lines_reads_as_empty:223` | reshaped | `A::test_a_journal_of_only_blank_lines_reads_as_empty[only-blank-lines]` | two rows added: `only-whitespace-and-an-unterminated-blank`, `an-empty-file` |
| `test_read_returns_lines_in_seq_order_not_file_order:229` | moved | `A::test_read_returns_lines_in_seq_order_not_file_order` | |
| `test_reading_a_journal_that_does_not_exist_raises:238` | reshaped | `A::test_a_missing_journal_raises_and_creates_nothing[default]` | |
| `test_a_non_json_line_names_the_file_and_the_line_number:246` | reshaped | `A::test_a_line_that_is_not_json_is_corrupt_and_named[a-bad-line]` | |
| `test_a_truncated_final_line_is_an_error_but_a_blank_one_is_not:256` | reshaped | `A::test_a_line_that_is_not_json_is_corrupt_and_named[a-truncated-terminated-final-line]`, `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds[a-blank-final-line]` | |
| `test_an_envelope_with_an_unknown_key_is_rejected:267` | reshaped | `A::test_a_line_that_is_no_valid_envelope_raises_a_validation_error[an-unknown-envelope-key]` | also with `ignore_torn_tail` |
| `test_ignore_torn_tail_skips_only_an_unterminated_last_line:275` | reshaped | `A::test_a_line_that_is_not_json_is_corrupt_and_named[a-torn-tail-not-ignored]`, `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds[a-torn-tail-ignored]` | |
| `test_ignore_torn_tail_still_rejects_a_bad_line_before_the_last:283` | reshaped | `A::test_a_line_that_is_not_json_is_corrupt_and_named[a-bad-line-before-a-torn-tail]` | |
| `test_ignore_torn_tail_still_raises_for_a_missing_journal:291` | reshaped | `A::test_a_missing_journal_raises_and_creates_nothing[ignore-torn-tail]` | |
| `test_reading_a_journal_that_does_not_exist_creates_no_data_dir:297` | reshaped | `A::test_a_missing_journal_raises_and_creates_nothing` | both rows check the data folder |
| `test_read_skips_a_line_whose_event_it_does_not_recognise:327` | reshaped | `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds[an-unknown-kind]` | every row checks every event read is `run_upsert` |
| `test_an_unrecognised_event_is_skipped_whatever_else_the_line_holds:337` | reshaped | `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds[an-unknown-kind-with-anything-else]` | |
| `test_an_unrecognised_event_without_a_valid_seq_still_raises:353` | reshaped | `A::test_a_line_that_is_no_valid_envelope_raises_a_validation_error[an-unknown-kind-without-seq]`, `[an-unknown-kind-with-seq-zero]` | |
| `test_a_line_without_a_string_event_or_not_an_object_still_raises:379` | reshaped | `A::test_a_line_that_is_no_valid_envelope_raises_a_validation_error[no-event]`, `[null-event]`, `[int-event]`, `[array]`, `[json-null]` | the five raw texts, unchanged |
| `test_read_passes_unknown_payload_keys_on_a_known_event_through:387` | moved | `A::test_read_passes_unknown_payload_keys_on_a_known_event_through` | |
| `test_ignore_torn_tail_and_an_unrecognised_event_are_both_skipped:398` | reshaped | `A::test_read_skips_blank_lines_torn_tails_and_unknown_kinds[a-torn-tail-and-an-unknown-kind]`, `A::test_a_line_that_is_not_json_is_corrupt_and_named[a-torn-tail-after-an-unknown-kind]` | |
| `test_ts_text_is_how_a_journal_line_writes_its_ts:410` | reshaped | `D::test_ts_text_is_how_a_journal_line_writes_its_ts` | a table instead of a loop, a third row `another-offset-is-kept-not-turned-to-utc`; `JournalLine.ts_text` (Finding 7) |
| `test_unimportable_line_error_is_a_journal_error:451` | left | | `UnimportableLineError` is `migrate`'s, not brought over (Finding 6) |
| `test_read_verbatim_keeps_the_ts_string_and_maps_every_field:459` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_keeps_retired_keys_and_cancelled_untouched:494` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_skips_blank_lines:513` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_skips_a_torn_tail_and_reports_its_line:522` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_imports_a_json_final_line_without_newline:533` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_refuses_a_non_json_line_that_ends_in_newline:542` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_refuses_a_non_json_line_before_the_last:553` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_refuses_a_malformed_envelope:609` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_imports_an_unknown_event_kind:620` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_orders_lines_by_seq:630` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_of_an_empty_file_has_no_lines:638` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_of_a_missing_file_raises_missing_journal:646` | left | | `read_verbatim`, not brought over (Finding 6) |
| `test_read_verbatim_refuses_invalid_utf8_unless_it_is_the_torn_tail:655` | left | | `read_verbatim`, not brought over (Finding 6) |

## Added

- `D::test_a_journal_line_refuses_a_bad_envelope`: an unknown key, a `seq` of 0 or below, an empty `run_id`, an
  unknown kind and a missing `ts` are refused by the model itself.
- `D::test_from_record_keeps_a_known_line_and_skips_an_unknown_kind`: the decision of `am:154-163`, without a file.
- `D::test_from_record_refuses_what_it_cannot_skip`: an unknown kind with no positive `seq`, an unknown envelope key,
  a missing, `null` or non-string `event`, and a value that is no object.
- `E::test_the_journal_errors_are_runtime_errors`: split from `am:47`'s `issubclass` lines (also named in that row).
- `L::test_the_store_files_are_named_under_the_data_folder[the journal is journal.jsonl in the run's folder]`: a row
  of an existing test.
- `A::test_lines_end_only_at_a_newline`: `\r\n` lines, with and without a torn tail, and a raw ` ` in a string.
- `A::test_a_form_feed_does_not_end_a_line`: a form feed before a line makes it not JSON, `:2:`.
- `A::test_a_journal_that_is_not_utf8_raises_a_decode_error`: in a middle line and in a torn tail, unwrapped.
- `A::test_lines_with_the_same_seq_keep_their_file_order`: the sort by `seq` is stable.
- `A::test_a_folder_in_the_journal_place_raises_its_os_error`: `IsADirectoryError`, not `MissingJournalError`.
````

- [ ] **Step 3: Recount the table**

Run: `grep -c '^| `test_' docs/project/engine-test-map/test_journal.md; grep -c '| left |' docs/project/engine-test-map/test_journal.md; grep -c '^- `' docs/project/engine-test-map/test_journal.md`
Expected: `39` rows, `18` left (so 21 mapped), and the `## Added` list has `10` entries (the third count also counts
any other `- \`` lines; read the `## Added` section and count its 10 items by eye if it differs).

- [ ] **Step 4: Add the row to the milestone-2 table in `README.md`**

After the line

```markdown
| [test_contention.md](test_contention.md) | `tests/store/test_contention.py` | `36516290` | 6 | 6 | 0 | 0 |
```

add

```markdown
| [test_journal.md](test_journal.md) | `tests/store/test_journal.py` | `0a1acfbb` | 39 | 21 | 18 | 10 |
```

- [ ] **Step 5: Add the findings block to `README.md`**

After item 24 of *Milestone 2 findings* (the paragraph ending `[test_contention.md, Finding 4](test_contention.md#findings)`),
add:

```markdown

**test_journal.md**

25. No production code reads a journal file yet, so `JournalFile` has no port. The card that first uses it adds the
    port; if none does, the parent story decides whether it stays. Flagged for the maintainer.
    [test_journal.md, Finding 1](test_journal.md#findings)
26. The envelope's users (`store/events.py`, `store/replay.py`, `store/writer.py`, the CLI's read side, `dispatch.py`)
    come with later cards; until then the frozen line is proved by the unit tests only, and against `am`'s real output
    by the milestone's outside proof. None, by design. [test_journal.md, Finding 2](test_journal.md#findings)
27. The decision whether a decoded line is kept, skipped or an error moved onto `JournalLine.from_record`, because an
    adapter may not import `pydantic`. None, by design. [test_journal.md, Finding 3](test_journal.md#findings)
28. The reader reads the file whole through `LocalFiles.read_text` and cuts it at `\n` only, as `readlines()` did.
    None, by design. [test_journal.md, Finding 4](test_journal.md#findings)
29. Four source-scan tests are left; `xarch check --strict` holds what they held. None, by design.
    [test_journal.md, Finding 5](test_journal.md#findings)
30. The fourteen `read_verbatim` tests are left: `migrate` is not brought over. None, by design.
    [test_journal.md, Finding 6](test_journal.md#findings)
31. `ts_text` is `JournalLine.ts_text`, a static method, because `domain/` holds no top-level function. None, by
    design. [test_journal.md, Finding 7](test_journal.md#findings)
```

- [ ] **Step 6: Update *Not yet brought over* in `README.md`**

In the **Source files** table, in the row `| 2, \`runstore\` | ...`, replace
`store/{backup,checkpoints,events,journal,leases,outbox,queries,replay,writer}.py` with
`store/{backup,checkpoints,events,leases,outbox,queries,replay,writer}.py`.

In the row `| not brought over | ...` of the same table, replace the end of the row
`` `_refuse_unmigrated`, `open_db_for_migration`) and `_ADDED_COLUMNS` (design l. 100-101) |`` with
`` `_refuse_unmigrated`, `open_db_for_migration`) and `_ADDED_COLUMNS`, `store/journal.py`'s verbatim reader (`_ENVELOPE_KEYS`, `VerbatimLine`, `VerbatimJournal`, `UnimportableLineError`, `_is_int`, `_verbatim`, `read_verbatim`) (design l. 100-101) |``.

In the sentence under the table, replace
`Milestone 2 brought over \`store/projects.py\` in full, \`store/db.py\` (all but the migration marker code, which is not`
`brought over), and \`paths.py\` in part.` (it spans two lines in the file; keep the wrapping at 120 characters or
less) with:

```markdown
Milestone 2 brought over `store/projects.py` in full, `store/db.py` (all but the migration marker code, which is not
brought over), `store/journal.py` (all but its verbatim reader, which is not brought over), and `paths.py` in part.
```

In the **Test files** table, in the row `| 2 | ...`, replace
`tests/store/test_{backup,checkpoints,events,journal,leases,outbox,queries,replay,writer}.py` with
`tests/store/test_{backup,checkpoints,events,leases,outbox,queries,replay,writer}.py`. In the row
`| not brought over | ...`, replace `` `tests/legacyhelpers.py` (helper) `` with
`` `tests/legacyhelpers.py` (helper; its `journal_line` and `write_journal` are reshaped in [test_journal.md](test_journal.md)) ``.

- [ ] **Step 7: Check the edits**

Run: `grep -n "journal" docs/project/engine-test-map/README.md`
Expected: the new table row, items 25-31, the two `store/{...}` and `tests/store/test_{...}` lists without `journal`,
the verbatim reader in the "not brought over" source row, the sentence naming `store/journal.py`, and the
`legacyhelpers.py` note. Nothing else in the file changed (`git diff --stat` shows only `README.md` and the new map).

- [ ] **Step 8: Run the three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, `OK: no violations`.

- [ ] **Step 9: Commit**

```bash
git add docs/project/engine-test-map/test_journal.md docs/project/engine-test-map/README.md
git commit -m "Engine test map: test_journal.md and its row and findings (0a1acfbb)"
```

---

## Self-review (done while planning)

- **Spec coverage.** B1 → Task 1 Step 5 (`ts_text` as a static method: call 1). B2 → Task 1 Step 4. B3 → Task 1
  Step 6. B4 steps 1-6 → Task 2 Step 4 (step 1: `read_text`, `MissingJournalError`, `UnicodeDecodeError` and other
  `OSError`s unwrapped; step 2: `split("\n")`; step 3: `strip()`; step 4: torn tail and `CorruptJournalError ... from
  error`; step 5: `from_record`; step 6: `sorted`, stable). T1 rows 1-7 → `test_journal.py`; T2 row 8, T3 row 9 →
  Task 1 Step 2; T4 rows 10-19 → `test_journal_file.py` (row 18's form feed is its own test: call 2). The map and the
  README → Task 3. Out of scope items are not touched.
- **Proved while planning.** All four code files and the test edits were written in this worktree, run (4859 passed),
  `ruff check` clean and `xarch check --strict` `OK: no violations`, then removed; Step 6 of Task 2's `splitlines`
  swap failed exactly the two named tests.
- **Placeholders.** None: every code step holds the whole file or the exact lines.
- **Types.** `JournalLine.from_record`, `JournalLine.ts_text`, `StoreLayout.journal_path`, `JournalFile(layout, files,
  run_id)`, `read(*, ignore_torn_tail=False)` are spelled the same in every task, the map and the README.
- **Review Focus.** Five lines, each with its test in Task 1 or Task 2.
<!-- task-pipeline: validated -->
