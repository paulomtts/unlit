# 03.2.2.1 runstore: the journal line and its event kinds — spec

Card `0a1acfbb`, milestone 2 (`runstore`) of phase 03, the first subtask of story S2 (`86b34d2b`). Built on card
`36516290` (03.2.1.3, head `e1a7181`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`
(cited as *design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`
(cited as `am:<path>:<line>`, paths under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

## Intent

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

## Inherited constraints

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

## Placement (verified with `uv run xarch where`)

| What | Goes to | Why |
|---|---|---|
| `JOURNAL_NAME`, `EventKind`, `NODE_KINDS`, `JournalLine`, `ts_text` (`am:15-84`), with the private `_TS`, `_EVENT_KINDS`, `_UnknownEventLine` (`am:68`, `:77`, `:87-99`) | `unlit/modules/runstore/domain/journal.py` | domain: a value and its validation, no database, no clock; `pydantic` allowed |
| The classification step of `Journal._scan` (`am:154-163`) | `JournalLine.from_record`, a classmethod in the same file | it names `_UnknownEventLine` and `JournalLine.model_validate`'s errors; the adapter may not import `pydantic` and no file may read another's private name |
| `JournalError`, `MissingJournalError`, `CorruptJournalError` (`am:36-45`) | `unlit/modules/runstore/domain/errors.py` | "the errors the module's rules raise, each named for the module's thing" (domain litmus); beside `StoreSchemaError` and `StoreBusyError` |
| `<data dir>/runs/<run_id>/journal.jsonl` (`am:112`) | `StoreLayout.journal_path(run_id)` in `unlit/modules/runstore/domain/store_layout.py` | where the store's files are is `StoreLayout`'s; `paths.data_path()` is not brought over |
| `Journal` (`am:102-178`) | `JournalFile` in `unlit/modules/runstore/adapters/journal_file.py` | reads a file: an adapter; renamed so the adapter is not mistaken for the domain file of the same stem (flagged, 1) |

Nothing goes to `application/ports/`, `application/logic/`, `contract/`, `domain/published.py`, `kernel/` or
`bootstrap/`. `RunsDatabase`, `DbProjects`, `LocalRunTree`, `BusyRetry` and `LocalFiles` are not changed.

## Behaviour

### B1. `unlit/modules/runstore/domain/journal.py`

| Name | Behaviour |
|---|---|
| `JOURNAL_NAME = "journal.jsonl"` | The file name of a run's journal in the run's folder. |
| `EventKind` | `Literal["run_upsert", "story_upsert", "subtask_upsert", "phase_upsert", "attempt_upsert", "control_requested", "control_handled", "lease_acquired", "lease_taken_over", "claim_conflict"]`, in that order. Its docstring is `am:29-33`'s: the five `*_upsert`s each record one node of the run tree, a status transition being the same node recorded again; the other five record lease and control facts in the `events` table only, no tree reader folds them, and none is ever written to a journal file. |
| `NODE_KINDS: frozenset[str]` | Exactly the five `*_upsert` kinds; a subset of `EventKind`. |
| `JournalLine` | A `pydantic` `BaseModel`, `model_config = ConfigDict(extra="forbid")`, fields in this order: `seq: int = Field(gt=0)`, `ts: datetime`, `run_id: str = Field(min_length=1)`, `event: EventKind`, `story: str \| None = None`, `card: str \| None = None`, `phase: str \| None = None`, `attempt: int \| None = None`, `payload: dict[str, Any] = Field(default_factory=dict)`. Any other key raises `pydantic.ValidationError` naming the key; so do a `seq` of `0` or below, an empty `run_id`, an `event` outside `EventKind`, and a missing `seq`, `ts`, `run_id` or `event`. `payload` is an untyped dict: any key inside it passes through. Validated as `pydantic` validates it (lax mode, as in `am`). |
| `JournalLine.from_record(record: object) -> JournalLine \| None` (classmethod) | The decision of `am:154-163`, given one decoded JSON value. If `record` is a `dict` whose `"event"` is a `str` outside `EventKind`: validate it as `_UnknownEventLine` (`extra="ignore"`, only `seq: int = Field(gt=0)`) and return `None`; a missing or non-positive `seq` raises `ValidationError` naming `seq`, everything else on the line is ignored (a bad `ts`, an unknown envelope key, a non-string `story`, a non-int `attempt`, any payload). Otherwise return `JournalLine.model_validate(record)`: a `dict` with no `"event"`, a `null` or non-string `event`, a list, `null`, a number or a string raises `ValidationError`. |
| `ts_text(ts: datetime) -> str` | `TypeAdapter(datetime).dump_python(ts, mode="json")`: `ts` exactly as a `JournalLine` writes it in JSON mode, e.g. `2026-10-07T05:48:08.123456Z`; a whole second has no fraction (`2026-10-07T05:48:08Z`). A `JournalLine` given that text as `ts` equals the one given the `datetime`. |

### B2. The errors, `unlit/modules/runstore/domain/errors.py`

| Name | Behaviour |
|---|---|
| `JournalError(RuntimeError)` | "The journal could not be read as an append-only log of this run." No `__init__` of its own. |
| `MissingJournalError(JournalError)` | "There is no journal file for this run: a missing run, not an empty one." |
| `CorruptJournalError(JournalError)` | "A journal line is not JSON. Names the file and the 1-based line number." |

### B3. `StoreLayout.journal_path(run_id: str) -> Path`

`self.run_path(run_id) / JOURNAL_NAME`. Docstring: "The journal file of the run `run_id`, `journal.jsonl` in the run's
folder." Like every `StoreLayout` name, it reads and creates nothing.

### B4. `JournalFile`, `unlit/modules/runstore/adapters/journal_file.py`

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

### Docstring wording

`am`'s docstrings come over with `am` written `unlit` ("a newer `unlit` may have journalled an event kind this
version's `EventKind` does not list", "as an older `unlit` wrote it"). References to `am`'s own documents and names
that do not exist here are dropped, not renamed: "the §9 tree" becomes "the run tree", "`models._Model`" becomes "the
run records". The module docstring is not carried (the repository's files have none); `am:1-3`'s sentence that the
files an older version wrote are read, never changed, moves to `JournalFile`'s docstring. Kind names, field names and
the two error messages are unchanged.

### Error paths, in one place

- No journal file: `MissingJournalError` naming the run id and the path; nothing created.
- A non-JSON line, not a skippable torn tail: `CorruptJournalError` naming `path:line:`, from the decode error.
- A JSON line that is not a valid envelope (unknown envelope key on a known event, missing or non-string `event`, not
  an object, bad `seq`, empty `run_id`, bad `ts` on a known event): `pydantic.ValidationError`, unwrapped.
- A line with an unknown string event and no positive `seq`: `pydantic.ValidationError` naming `seq`.
- Bytes that are not UTF-8: `UnicodeDecodeError`, unwrapped.

## Tests

Every test is unit tier: `xarch where` gives each path below the unit tier. Adapter tests use real files under
`tmp_path` with a real `LocalFiles()`, as `tests/modules/runstore/adapters/test_local_run_tree.py` does. No test reads
the environment, calls `.resolve()`, imports a private name, or asserts time. A test file may import
`pydantic.ValidationError` (checked: only production adapter code is barred from `pydantic`). Rows sharing a shape are
one parametrized table, each row a `pytest.param(..., id="<what it shows>")`.

### T1. `tests/modules/runstore/domain/test_journal.py` (unit: pure values)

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

### T2. `tests/modules/runstore/domain/test_errors.py` (unit, added to the existing file)

8. `test_the_journal_errors_are_runtime_errors` (`am:47`'s `issubclass` lines, reshaped): `JournalError` subclasses
   `RuntimeError`; `MissingJournalError` and `CorruptJournalError` subclass `JournalError`.

### T3. `tests/modules/runstore/domain/test_store_layout.py` (unit, one row added)

9. A row `the journal is journal.jsonl in the run's folder` in `test_the_store_files_are_named_under_the_data_folder`:
   `LAYOUT.journal_path("run-abc") == Path("/d/runs/run-abc/journal.jsonl")` (added; `am:208`'s path assertion).

### T4. `tests/modules/runstore/adapters/test_journal_file.py` (unit: the adapter on real files)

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

### Existing tests, unchanged

Every other test of the suite stays as it is; `test_errors.py` gains row 8 and `test_store_layout.py` gains row 9
only.

## The test map

### `docs/project/engine-test-map/test_journal.md` (new, 39 rows)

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

### `docs/project/engine-test-map/README.md`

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

## Hand-off to the planner

Suggested tasks, each ending with all three gates green; run `uv run xarch where` on each new path first:

1. The errors (B2) with T2, and `domain/journal.py` (B1) with T1, and `StoreLayout.journal_path` (B3) with T3.
2. `JournalFile` (B4) with T4.
3. The maps: `test_journal.md` and `README.md`.

Docstrings state contracts only; no `#` comments; lines within 140 characters (`ruff`). Check `xarch check --strict`
after each task: a domain or adapter file no test reaches is `weak`, and a method that only forwards is `weak` too, so
`JournalFile.read` holds the scan itself (or calls a private helper that does), not a bare call through.

### Review focus candidates

1. A non-JSON line that ends in `\n`, or is not the last, is never skipped, even with `ignore_torn_tail` (T4 row 14,
   `a-terminated-bad-last-line-ignoring`, `a-bad-line-before-a-torn-tail`).
2. Lines are cut at `\n` only: a raw ` ` inside a JSON string does not split a line, and line numbers in
   `CorruptJournalError` match the file's (T4 row 18).
3. An unknown kind is skipped only with a positive `seq`; a `null`, number or missing `event` is never treated as
   unknown (T1 row 7, T4 row 16).
4. A missing journal creates no folder, the data folder included, with or without `ignore_torn_tail` (T4 rows 10,
   13).
5. `ts_text` writes `Z`, not `+00:00`, and no fraction on a whole second (T1 row 4): the frozen line's text.

## Out of scope

- `read_verbatim`, `VerbatimLine`, `VerbatimJournal`, `UnimportableLineError`, `migrate`, `export`,
  `store/legacy.py`: not brought over.
- `store/events.py` (`journal_line`, `run_lines`), `store/replay.py`, `store/writer.py`, the CLI's read side,
  `dispatch.py`, and any port for the reader or `bootstrap/` wiring of `JournalFile`: later cards of story S2 and
  beyond.
- Handing `JournalLine` or `EventKind` out through `contract/` or `domain/published.py`: the card whose other module
  first names them.
- Any change to the profile, `tests/scenario/`, `tests/architecture/test_rules.py`, `pyproject.toml`, `LocalFiles`,
  or the `am` checkout.

## Calls flagged for the maintainer

1. **`Journal` becomes `JournalFile`, an adapter with no port.** The domain file is `journal.py`; an adapter class of
   the same name in `adapters/journal.py` would read as the same thing. It takes `StoreLayout` and `LocalFiles`
   instead of reading `paths.data_path()`. Its behaviour is `am`'s.
2. **The decoded-line decision moves onto `JournalLine` as `from_record`.** Needed because `adapters/` may not import
   `pydantic` and no file reads another's private `_UnknownEventLine`; the reader's behaviour is unchanged.
3. **The errors live in `domain/errors.py`**, not beside the envelope, as the module's other errors do.
4. **The reader may have no user at all** (`test_journal.md` Finding 1): `am` writes no journal files and only
   `migrate` read them. It is brought over because the card names it; the parent story may drop it later.
