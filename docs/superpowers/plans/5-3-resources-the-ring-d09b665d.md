STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 5.3 resources: the ring's record — design spec

Card `d09b665d-6b41-42df-96d2-b5fe2452d4e4`, story 5 of M08 ("Governor: the machine and its history"), Task 5.3 of
the M08 plan. Blocked by card 5.2 (`a96f10f1`), which is merged on this branch (`HostLoad` exists in
`unlit/modules/resources/domain/host.py`).

Parent design: `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch
`docs/m08-recut-spec` (read it with `git show docs/m08-recut-spec:<path>`), called **D** below.
Parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, called **P** below
(Task 5.3 at P:489-515, Global Constraints at P:20-42, "How every task runs" at P:88-98).
Sibling specs: `docs/superpowers/specs/5-1-resources-the-3291fe9b.md`, `docs/superpowers/specs/5-2-resources-the-live-a96f10f1.md`.

The card names its spec sections as 8.3 ("The window") and 8.5 ("Damage"): in D these are the paragraph
**The window** of section 8.3 "The inputs" (D:270-273) and the paragraph **Damage** of section 8.5 "The law"
(D:335-338).

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no
`uv run pytest -q -n 4`) and never a whole folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit
and the whole suite, with the run's temp folder on disk, does not fit in it. Run only the test file this spec names,
plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
Reviewer: do not run the suite either; the stage after you does.

The plan written from this spec **must open with this exact first line**:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

The commands a step may run are exactly:

```
uv run pytest -q tests/modules/resources/application/logic/test_ring_codec.py
uv run ruff check
uv run xarch check --strict
```

## 1. What this card delivers

The fixed 64-byte record of the governor's sample ring, and a **pure codec** over it: `pack` turns one sample into
its 64 bytes, `offset_of` gives the place of a sequence number in the ring, and `read_ring` turns the bytes of a
whole ring file into the samples it holds, in sequence order, with a flag that says whether the ring is damaged.

The ring is 240 records of 64 bytes, one hour at one sample per 15 s; record `n` is at offset `(seq mod 240) x 64`; a
record carries a magic number, a format version, the sequence number, the wall-clock time, the values of the load
and a CRC-32 of the rest (D:270-273). A wrong CRC at the place the writer writes next is a write in flight and is
skipped; a file of the wrong size, or any other record that is neither empty nor valid, is damage (D:335-338).

No file is read or written by this card; there is no I/O, no clock and no lock. The codec is what card 5.4 uses to
read and write the file (P:517-545, "Consumes: `FlockFiles`, `read_ring`, `pack`, `offset_of`").

## 2. Files

| File | Part (`uv run xarch where`) | What it holds |
|---|---|---|
| Create `unlit/modules/resources/domain/sample.py` | `domain/` of module `resources`; may import own `domain/`, `kernel/` | `Sample`, `RingRead` |
| Create `unlit/modules/resources/application/logic/ring_codec.py` | `application/logic/`; may import own `application/logic/` and `domain/`, `kernel/`; libraries: none (stdlib `struct`, `zlib`, `math` only) | `RING_RECORDS`, `RECORD`, `pack`, `offset_of`, `read_ring` |
| Create `tests/modules/resources/application/logic/test_ring_codec.py` | unit tier (the `tested by` of `ring_codec.py`) | the tests of section 5 |

The folder `tests/modules/resources/application/logic/` exists with its `__init__.py`. Placement follows D:469-470
(`sample.py` with `Sample`, `RingRead` among the values; `ring_codec.py` among the pure rules).

`xarch where` names `tests/modules/resources/domain/test_sample.py` as the test of `sample.py`. `host.py` in the same
folder has no such file and the gate is green, because a test reaches it; `test_ring_codec.py` reaches `sample.py`
the same way. Create `test_sample.py` only if `uv run xarch check --strict` reports `sample.py` as reached by no test,
and then follow the `fix:` line of that finding.

## 3. Observable behavior

### 3.1 The values (`domain/sample.py`)

Both are frozen dataclasses, in the style of `HostLoad` (P:497-498):

- `Sample(seq: int, at: float, load: HostLoad, agents_running: int, gates_running: int)`: the `seq`-th sample of the
  machine, taken at `at` (Unix seconds, wall clock), with the live load `load` and the number of `agent` and `gate`
  slots held at that moment (D:264).
- `RingRead(samples: tuple[Sample, ...], damaged: bool)`: the samples a ring holds, in ascending `seq` order, and
  whether the ring is damaged.

They hold no rule and no validation: a docstring on each states the contract above.

### 3.2 The record (`application/logic/ring_codec.py`)

Constants, each with a docstring under it (the convention of `host_text.py`):

- `RING_RECORDS = 240` (P:38, D:270).
- `RECORD = struct.Struct("<HBBQdffffffIIHHII")`, `RECORD.size == 64` (P:499-502). Fields in this order:

| # | Field | Format | Written by `pack` |
|---|---|---|---|
| 1 | magic | `H` | `0x756C` |
| 2 | version | `B` | `1` |
| 3 | flags | `B` | `0` |
| 4 | seq | `Q` | `sample.seq` |
| 5 | at | `d` | `sample.at` |
| 6-11 | load1, cpu_some10, mem_some10, mem_some60, mem_full10, io_some10 | `f` x 6 | the `HostLoad` value, or NaN when it is `None` |
| 12-13 | mem_available_mb, swap_used_mb | `I` x 2 | the `HostLoad` value, or `0xFFFFFFFF` when it is `None` |
| 14-15 | agents_running, gates_running | `H` x 2 | the two counts |
| 16 | reserved | `I` | `0` |
| 17 | crc | `I` | `zlib.crc32` of bytes 0-59 of the record |

The six load values are stored as 32-bit floats: what reads back is the value rounded to float32 (a value exact in
float32, such as `0.5` or `12.25`, reads back equal). `at` is a 64-bit float and reads back exactly.

### 3.3 `pack(sample: Sample) -> bytes`

Returns the 64 bytes of the table above. It raises `ValueError` when a value does not fit its field:

- `seq` below 0 or above `2**64 - 1`;
- `agents_running` or `gates_running` below 0 or above `0xFFFF`;
- `mem_available_mb` or `swap_used_mb` below 0 or at or above `0xFFFFFFFF` (that value means "missing", so a real
  value never takes it);
- a load float whose magnitude is beyond the float32 range.

`pack` never returns bytes that `read_ring` would read as a different sample than the one given (apart from the
float32 rounding).

### 3.4 `offset_of(seq: int) -> int`

`(seq % RING_RECORDS) * RECORD.size`: `offset_of(0) == 0`, `offset_of(1) == 64`, `offset_of(239) == 15296`,
`offset_of(240) == 0`, `offset_of(241) == 64`.

### 3.5 `read_ring(data: bytes) -> RingRead`

`data` is the whole content of a ring file.

1. `data == b""` is an empty ring: `RingRead((), False)`. A file not yet written is not damage.
2. `len(data) != RING_RECORDS * RECORD.size` (any other length, shorter or longer) is damage:
   `RingRead((), True)`. No record of it is decoded.
3. Otherwise `data` is cut into 240 records of 64 bytes, record `i` at offset `i * 64`. Each record is one of:
   - **empty**: all 64 bytes are zero. It is not a sample and not damage.
   - **valid**: magic `0x756C`, version `1`, the CRC matches `zlib.crc32` of its first 60 bytes, **and** it sits at
     its own place, `offset_of(seq) == i * 64`. Flags and reserved are not checked beyond the CRC.
   - **bad**: neither empty nor valid (wrong CRC, wrong magic, wrong version, or a valid-looking record at a place
     that is not `offset_of(its seq)`).
4. Each valid record becomes a `Sample`: a float field that is NaN reads back as `None`, an integer load field equal
   to `0xFFFFFFFF` reads back as `None`, every other value as read.
5. The **newest seq** is the largest `seq` of the valid records. A bad record at `offset_of(newest seq + 1)` is a
   write in flight (a torn record) and is skipped: not a sample and not damage (D:335-336).
6. Any other bad record sets `damaged = True` (D:336-337). A ring with no valid record has no newest seq, so no place
   is "the place the writer writes next", and every bad record in it is damage (decision 6.2).
7. `samples` holds every valid record, ordered by `seq`, never by place (D:296: "Ordered by sequence number, never by
   time"; the wrap means place order and seq order differ). This holds whether `damaged` is set or not: a damaged ring
   still lists the valid samples it holds.

`read_ring` never raises on any `data` of type `bytes`.

### 3.6 Error paths, summed up

| Input | Result |
|---|---|
| `b""` | `RingRead((), False)` |
| length not 15360 | `RingRead((), True)` |
| 15360 zero bytes | `RingRead((), False)` |
| valid records only | `RingRead(<them by seq>, False)` |
| a bad record at `offset_of(newest + 1)`, the rest valid or empty | `RingRead(<valid by seq>, False)` |
| a bad record anywhere else | `RingRead(<valid by seq>, True)` |
| bad records and no valid one | `RingRead((), True)` |
| a value `pack` cannot hold | `ValueError` from `pack` |

## 4. Out of scope

- The ring **file**, its folder, its creation at 240 x 64 zero bytes, its `flock`, `SampleRing` and
  `FlockSampleRing`, and emptying a damaged ring: card 5.4 (P:517-545).
- When a sample is taken and who writes it (D:277-289): card 7.3.
- What damage does to the limits (the floor for both classes, no raise) and the time filter, breaks and replay of the
  law: cards 6.2 and 6.3 (P:583-642).
- The `state` and reasons `ring damaged` shown by `unlit status`: cards 7.4 and 10.1.
- SQLite: the ring is not in SQLite (D:270-271). `SCHEMA_VERSION` stays 1; no workflow digest changes.
- No port, adapter, service or module skeleton is added; no test-map row changes (no test is renamed or removed).

## 5. Tests

All in `tests/modules/resources/application/logic/test_ring_codec.py`, **unit tier**: `pack`, `offset_of` and
`read_ring` are pure functions over bytes and domain values, so the test builds bytes in memory and calls them; no
file, no `tmp_path`, no clock and no fake is needed (P:26-28: fake only the edges; there are none here). The values
used are exact in float32. Helpers are plain functions in the test file (no `Fake*` class): one that builds a
`Sample` from a `seq`, `at` and full `HostLoad`, and one that lays packed records into a `bytearray` of
`RING_RECORDS * 64` zero bytes at `offset_of(seq)`.

The seven tests the card names (P:508-511):

1. `test_a_sample_packs_to_64_bytes_and_reads_back` — `pack` of a sample with every value present returns 64 bytes
   whose first two bytes are the magic in little-endian (`b"\x6c\x75"`); laid into a ring at `offset_of(seq)` and read,
   it is the only sample, equal to the original, and `damaged` is `False`.
2. `test_missing_values_read_back_as_none` — a sample whose `HostLoad` has every value `None` packs (floats as NaN,
   integers as `0xFFFFFFFF`) and reads back with every value `None` and the counts and `at` as given.
3. `test_the_records_are_ordered_by_sequence_not_by_place` — samples 239, 240 and 241 laid at their offsets (240 and
   241 wrap to places 0 and 1, before 239 at place 239) read back as seqs `(239, 240, 241)`, not damaged.
4. `test_a_torn_record_where_the_next_write_goes_is_skipped` — samples 1, 2 and 3 valid, and a non-zero record with a
   wrong CRC (a valid record of seq 4 with one byte flipped, or half of it written over zeros) at `offset_of(4)`:
   read gives seqs `(1, 2, 3)` and `damaged` is `False`.
5. `test_a_bad_record_elsewhere_is_damage` — samples 1, 2 and 3 valid, and a bad record at another place than
   `offset_of(4)`: `damaged` is `True` and the samples are still `(1, 2, 3)`. Parametrized over the kinds of bad
   record: a flipped byte (wrong CRC) at `offset_of(10)`; a wrong magic with a matching CRC; a wrong version with a
   matching CRC; and a valid record of seq 7 copied to `offset_of(8)` (not its own place).
6. `test_a_file_of_the_wrong_size_is_damage` — parametrized over `RING_RECORDS * 64 - 1`, `RING_RECORDS * 64 + 64`
   and `64` bytes (the last holding one valid record): each reads as `RingRead((), True)`.
7. `test_an_empty_file_is_an_empty_ring` — `read_ring(b"")` and `read_ring(bytes(RING_RECORDS * 64))` both equal
   `RingRead((), False)`.

Added by this spec, for the behavior of sections 3.3 to 3.5 that the seven do not pin:

8. `test_a_ring_with_only_a_bad_record_is_damage` — one bad record and no valid one: `RingRead((), True)`
   (decision 6.2).
9. `test_a_value_the_record_cannot_hold_is_refused` — parametrized: `seq=-1`, `agents_running=0x10000`,
   `gates_running=-1`, `mem_available_mb=0xFFFFFFFF`, `swap_used_mb=-1`, `load1=1e39`: each `pack` raises
   `ValueError`.
10. `test_the_place_of_a_sequence_wraps_every_240` — `offset_of` of 0, 1, 239, 240, 241 and 480 is 0, 64, 15296, 0,
    64 and 0.

**Fails with** (before the code exists): `ModuleNotFoundError: No module named
'unlit.modules.resources.application.logic.ring_codec'` (P:513).

No test asserts on the wall clock: `at` is a fixed literal (such as `1_766_400_000.0`), never `time.time()`.

## 6. Decisions

1. **A valid record must sit at its own place.** D:270-271 fixes "record `n` is at offset `(seq mod 240) x 64`". A
   record whose CRC is right but whose seq belongs to another place was not written by a correct writer at that
   place; trusting it would let one stale or copied record shadow a real one in the replay. It is bad, hence damage
   (or skipped when it is at the next write's place).
2. **No valid record: every bad record is damage.** The torn-write exception is defined by the newest seq
   (P:504); without one the reader cannot know where the next write goes. The cost is that a reader that races the
   very first write of an empty ring may once see `damaged`; the law then uses the floor, which is where an empty ring
   starts anyway (D:302-303), and the next read sees the finished record.
3. **A damaged ring still lists its valid samples.** The law ignores them when `damaged` is set (D:336-337, card
   6.3), but the status view may show the newest one; dropping them would lose information for no gain. A file of the
   wrong size lists none, since its records have no defined places.
4. **`pack` refuses what it cannot hold** instead of clamping or wrapping. A silently clamped value would read back as
   a different sample; `0xFFFFFFFF` in particular would read back as "missing".

## 7. Constraints inherited

- At most about 300 changed lines of code and tests; the card is green on its own (P:22, CLAUDE.md "Cutting cards").
- Gates green before the commit: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; fix the
  code, never the check (P:23-24). In the steps of this card, run them as section 0 says: the named test file, ruff
  and xarch; the verify step runs the full suite.
- `uv run xarch where <path>` before creating a file (P:25); done in section 2.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (P:27).
- No `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` not edited (P:28-30).
- Nothing under `tests/scenario/` edited; no workflow digest change; `SCHEMA_VERSION` stays 1 (P:31).
- Temporary files only through `tempfile` / `tmp_path` (P:32); this card's tests need none.
- No test asserts on the wall clock (P:35).
- `RING_RECORDS = 240`, record of 64 bytes, verbatim (P:38).
- Commit message: `feat(resources): the fixed record of the sample ring, with a checksum` (P:515), with the
  `Plan-Hash` trailer the card's branch needs.

---

# 5.3 resources: the ring's record Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

The commands a step may run are exactly:

```
uv run pytest -q tests/modules/resources/application/logic/test_ring_codec.py
uv run ruff check
uv run xarch check --strict
```

**Goal:** The fixed 64-byte record of the governor's sample ring and a pure codec over it: `pack`, `offset_of` and
`read_ring`, with damage and torn-write detection.

**Architecture:** Two frozen dataclasses, `Sample` and `RingRead`, in the new `unlit/modules/resources/domain/sample.py`
beside `HostLoad`. A pure codec in the new `unlit/modules/resources/application/logic/ring_codec.py` (stdlib `struct`,
`zlib`, `math` only): `pack` writes one record with a CRC-32, `offset_of` gives its place, and `read_ring` decodes a
whole ring file into the valid samples ordered by `seq`, plus a `damaged` flag. No file, clock, lock or port.

**Tech Stack:** Python 3.13 stdlib (`dataclasses`, `struct`, `zlib`, `math`), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/5-3-resources-the-ring-d09b665d.md` (prepended above, from "# 5.3 resources: the
ring's record — design spec" to the `---` line).

## Global Constraints

- At most about 300 changed lines of code and tests; green on its own. This plan adds about 295 lines in 3 new files.
- Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` green before the commit. The
  suite is run by the run's verify step, not by implement or review.
- Before you create a file, run `uv run xarch where <path>`. It was run for both source files (spec section 2).
  `sample.py` is `domain/`, `ring_codec.py` is `application/logic/` (libraries: none, so stdlib only).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- No `Fake*` class. Do not edit `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`.
- `tests/scenario/` untouched; no workflow digest change; `SCHEMA_VERSION` stays 1; no test-map row changes.
- Temporary files only through `tempfile` / `tmp_path`. This card's tests need none. Never write `/tmp` by name.
- No test asserts on the wall clock: `at` is the literal `1_766_400_000.0` plus `15 * seq`.
- `RING_RECORDS = 240`, record of 64 bytes, `RECORD = struct.Struct("<HBBQdffffffIIHHII")`, magic `0x756C`, version `1`.
- Table rows use `pytest.param(..., id=...)`. Ruff line length is 140. Ruff `PT011` needs a `match=` on
  `pytest.raises(ValueError)`.
- Commit message: `feat(resources): the fixed record of the sample ring, with a checksum`, plus the `Plan-Hash` trailer
  that the card's branch needs.

## Review Focus

Five inputs that the spec implies but its ten named tests do not cover. Each one has a row or a test in Task 1:

1. A load float that is a real NaN (not `None`). It would read back as `None`, which is a different sample (spec 3.3,
   last line). `pack` must raise `ValueError`: row `a load that is nan` in
   `test_a_value_the_record_cannot_hold_is_refused`.
2. A torn record when the next write wraps (newest seq 239, next place 0). It must be skipped, not damage: row
   `half a record after the wrap` in `test_a_torn_record_where_the_next_write_goes_is_skipped`.
3. A torn record at the next place **plus** a bad record elsewhere. Only the next place is excused, so the ring is
   damaged: `test_only_the_place_of_the_next_write_is_excused`.
4. The largest value each field holds (`seq = 2**64 - 1`, counts `0xFFFF`, `mem_available_mb = 0xFFFFFFFE`,
   `swap_used_mb = 0`). They must pack and read back equal, with no false "missing":
   `test_the_largest_values_a_field_holds_read_back`. Row `a seq beyond 64 bits` in the refusal test pins the other
   edge.
5. Non-zero flags or reserved field with a matching CRC (a later writer may set them). Spec 3.5: these are "not checked
   beyond the CRC", so the record is valid: `test_flags_and_reserved_are_not_checked`.

---

### Task 1: the ring's record and its codec

**Files:**
- Create: `unlit/modules/resources/domain/sample.py`
- Create: `unlit/modules/resources/application/logic/ring_codec.py`
- Test (create): `tests/modules/resources/application/logic/test_ring_codec.py` (the folder and its `__init__.py`
  exist)

**Interfaces:**
- Consumes (existing, unchanged): `HostLoad(load1: float | None, cpu_some10: float | None, mem_some10: float | None,
  mem_some60: float | None, mem_full10: float | None, io_some10: float | None, mem_available_mb: int | None,
  swap_used_mb: int | None)`, frozen, from `unlit/modules/resources/domain/host.py`. The field order is the order of
  the record's load fields.
- Produces (card 5.4 and later rely on these exact names):
  - `Sample(seq: int, at: float, load: HostLoad, agents_running: int, gates_running: int)`, frozen, in
    `unlit.modules.resources.domain.sample`.
  - `RingRead(samples: tuple[Sample, ...], damaged: bool)`, frozen, same module.
  - In `unlit.modules.resources.application.logic.ring_codec`: `RING_RECORDS: int = 240`,
    `RECORD: struct.Struct` (size 64), `MAGIC = 0x756C`, `VERSION = 1`, `MISSING = 0xFFFFFFFF`,
    `pack(sample: Sample) -> bytes`, `offset_of(seq: int) -> int`, `read_ring(data: bytes) -> RingRead`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/resources/application/logic/test_ring_codec.py` with exactly this content:

```python
import math
import zlib
from dataclasses import replace

import pytest

from unlit.modules.resources.application.logic.ring_codec import RECORD, RING_RECORDS, offset_of, pack, read_ring
from unlit.modules.resources.domain.host import HostLoad
from unlit.modules.resources.domain.sample import RingRead, Sample

AT = 1_766_400_000.0
FULL = HostLoad(
    load1=0.5,
    cpu_some10=12.25,
    mem_some10=3.0,
    mem_some60=1.5,
    mem_full10=0.25,
    io_some10=7.75,
    mem_available_mb=2210,
    swap_used_mb=512,
)
UNREAD = HostLoad(None, None, None, None, None, None, None, None)


def sample(seq: int, *, load: HostLoad = FULL, agents: int = 2, gates: int = 1) -> Sample:
    return Sample(seq=seq, at=AT + 15 * seq, load=load, agents_running=agents, gates_running=gates)


def ring(seqs: tuple[int, ...], *others: tuple[int, bytes]) -> bytes:
    data = bytearray(RING_RECORDS * RECORD.size)
    for seq, record in [(seq, pack(sample(seq))) for seq in seqs] + list(others):
        start = offset_of(seq)
        data[start : start + RECORD.size] = record
    return bytes(data)


def flipped(record: bytes) -> bytes:
    torn = bytearray(record)
    torn[20] ^= 0xFF
    return bytes(torn)


def half(record: bytes) -> bytes:
    return record[:32] + bytes(32)


def resealed(record: bytes, index: int, value: int) -> bytes:
    fields = list(RECORD.unpack(record))
    fields[index] = value
    body = RECORD.pack(*fields)[:60]
    return body + zlib.crc32(body).to_bytes(4, "little")


def test_a_sample_packs_to_64_bytes_and_reads_back():
    record = pack(sample(5))

    assert len(record) == 64
    assert record[:2] == b"\x6c\x75"
    assert read_ring(ring((), (5, record))) == RingRead((sample(5),), False)


def test_missing_values_read_back_as_none():
    given = sample(3, load=UNREAD, agents=4, gates=0)
    record = pack(given)
    fields = RECORD.unpack(record)

    assert all(math.isnan(value) for value in fields[5:11])
    assert fields[11:13] == (0xFFFFFFFF, 0xFFFFFFFF)
    assert read_ring(ring((), (3, record))) == RingRead((given,), False)


def test_the_records_are_ordered_by_sequence_not_by_place():
    assert read_ring(ring((240, 241, 239))) == RingRead((sample(239), sample(240), sample(241)), False)


@pytest.mark.parametrize("seqs, torn", [
    pytest.param((1, 2, 3), flipped(pack(sample(4))), id="a flipped byte after seq 3"),
    pytest.param((237, 238, 239), half(pack(sample(240))), id="half a record after the wrap"),
])
def test_a_torn_record_where_the_next_write_goes_is_skipped(seqs, torn):
    assert read_ring(ring(seqs, (seqs[-1] + 1, torn))) == RingRead(tuple(sample(seq) for seq in seqs), False)


@pytest.mark.parametrize("place, bad", [
    pytest.param(10, flipped(pack(sample(10))), id="a wrong crc"),
    pytest.param(10, resealed(pack(sample(10)), 0, 0x6C75), id="a wrong magic"),
    pytest.param(10, resealed(pack(sample(10)), 1, 2), id="a wrong version"),
    pytest.param(8, pack(sample(7)), id="a record away from its place"),
])
def test_a_bad_record_elsewhere_is_damage(place, bad):
    assert read_ring(ring((1, 2, 3), (place, bad))) == RingRead((sample(1), sample(2), sample(3)), True)


def test_only_the_place_of_the_next_write_is_excused():
    data = ring((1, 2, 3), (4, flipped(pack(sample(4)))), (10, flipped(pack(sample(10)))))

    assert read_ring(data) == RingRead((sample(1), sample(2), sample(3)), True)


@pytest.mark.parametrize("data", [
    pytest.param(bytes(RING_RECORDS * 64 - 1), id="one byte short"),
    pytest.param(bytes(RING_RECORDS * 64 + 64), id="one record long"),
    pytest.param(pack(sample(0)), id="one valid record"),
])
def test_a_file_of_the_wrong_size_is_damage(data):
    assert read_ring(data) == RingRead((), True)


def test_an_empty_file_is_an_empty_ring():
    assert read_ring(b"") == RingRead((), False)
    assert read_ring(bytes(RING_RECORDS * 64)) == RingRead((), False)


def test_a_ring_with_only_a_bad_record_is_damage():
    assert read_ring(ring((), (4, flipped(pack(sample(4)))))) == RingRead((), True)


@pytest.mark.parametrize("given, refusal", [
    pytest.param(sample(-1), "seq -1 does not fit", id="a negative seq"),
    pytest.param(sample(2**64), "seq 18446744073709551616 does not fit", id="a seq beyond 64 bits"),
    pytest.param(sample(1, agents=0x10000), "agents_running 65536 does not fit", id="too many agents"),
    pytest.param(sample(1, gates=-1), "gates_running -1 does not fit", id="negative gates"),
    pytest.param(
        sample(1, load=replace(FULL, mem_available_mb=0xFFFFFFFF)),
        "mem_available_mb 4294967295 does not fit",
        id="available memory equal to missing",
    ),
    pytest.param(sample(1, load=replace(FULL, swap_used_mb=-1)), "swap_used_mb -1 does not fit", id="negative swap"),
    pytest.param(sample(1, load=replace(FULL, load1=1e39)), "beyond the float32 range", id="a load beyond float32"),
    pytest.param(sample(1, load=replace(FULL, io_some10=math.nan)), "is NaN", id="a load that is nan"),
])
def test_a_value_the_record_cannot_hold_is_refused(given, refusal):
    with pytest.raises(ValueError, match=refusal):
        pack(given)


def test_the_largest_values_a_field_holds_read_back():
    given = sample(2**64 - 1, load=replace(FULL, mem_available_mb=0xFFFFFFFE, swap_used_mb=0), agents=0xFFFF, gates=0xFFFF)

    assert read_ring(ring((), (given.seq, pack(given)))) == RingRead((given,), False)


@pytest.mark.parametrize("index", [
    pytest.param(2, id="flags"),
    pytest.param(15, id="reserved"),
])
def test_flags_and_reserved_are_not_checked(index):
    assert read_ring(ring((), (5, resealed(pack(sample(5)), index, 1)))) == RingRead((sample(5),), False)


@pytest.mark.parametrize("seq, offset", [
    pytest.param(0, 0, id="the first"),
    pytest.param(1, 64, id="the second"),
    pytest.param(239, 15296, id="the last place"),
    pytest.param(240, 0, id="the wrap"),
    pytest.param(241, 64, id="after the wrap"),
    pytest.param(480, 0, id="the second wrap"),
])
def test_the_place_of_a_sequence_wraps_every_240(seq, offset):
    assert offset_of(seq) == offset
```

Notes for the engineer:
- `ring(seqs, *others)` lays `pack(sample(seq))` at `offset_of(seq)` for each seq in `seqs`, then each `(seq, record)`
  of `others` at `offset_of(seq)`. For `(8, pack(sample(7)))` that puts the record of seq 7 at the place of seq 8.
- `flipped` changes byte 20 (inside `at`), so the CRC no longer matches. `half` keeps the first 32 bytes and zeroes
  the rest, like a write that stopped halfway. `resealed` changes one field (index into `RECORD`'s 17 fields: 0 magic,
  1 version, 2 flags, 15 reserved) and writes a matching CRC.
- Every float value is exact in float32, so equality of the read-back `Sample` holds.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_ring_codec.py`
Expected: collection ERROR with
`ModuleNotFoundError: No module named 'unlit.modules.resources.application.logic.ring_codec'`.

- [ ] **Step 3: Write the domain values**

Create `unlit/modules/resources/domain/sample.py` with exactly this content:

```python
from dataclasses import dataclass

from unlit.modules.resources.domain.host import HostLoad


@dataclass(frozen=True)
class Sample:
    """The `seq`-th sample of the machine, taken at `at` (Unix seconds, wall clock), with the live load `load` and the
    number of `agent` and `gate` slots held at that moment."""

    seq: int
    at: float
    load: HostLoad
    agents_running: int
    gates_running: int


@dataclass(frozen=True)
class RingRead:
    """The samples a ring holds, in ascending `seq` order, and whether the ring is damaged."""

    samples: tuple[Sample, ...]
    damaged: bool
```

- [ ] **Step 4: Write the codec**

Create `unlit/modules/resources/application/logic/ring_codec.py` with exactly this content:

```python
import math
import struct
import zlib

from unlit.modules.resources.domain.host import HostLoad
from unlit.modules.resources.domain.sample import RingRead, Sample

RING_RECORDS = 240
"""The records of the ring: one hour at one sample per 15 seconds."""

RECORD = struct.Struct("<HBBQdffffffIIHHII")
"""The 64-byte record of one sample, little-endian: magic, version, flags, seq, at, the six load floats (`load1`,
`cpu_some10`, `mem_some10`, `mem_some60`, `mem_full10`, `io_some10`), `mem_available_mb`, `swap_used_mb`,
`agents_running`, `gates_running`, a reserved word, and the CRC-32 of the 60 bytes before it."""

MAGIC = 0x756C
"""The first field of every record."""

VERSION = 1
"""The record format this codec writes and reads."""

MISSING = 0xFFFFFFFF
"""The value of an integer load field that could not be read."""

_BODY = struct.Struct(RECORD.format[:-1])
_EMPTY = bytes(RECORD.size)
_FLOAT32 = struct.Struct("<f")


def offset_of(seq: int) -> int:
    """The byte offset of the record of `seq` in the ring: `(seq % RING_RECORDS) * RECORD.size`."""
    return (seq % RING_RECORDS) * RECORD.size


def pack(sample: Sample) -> bytes:
    """The `RECORD.size` bytes of `sample`, a `None` load float written as NaN and a `None` load integer as `MISSING`,
    the CRC-32 of the first 60 bytes last. Raises `ValueError` when a value does not fit its field: `seq` outside
    `0..2**64-1`, a slot count outside `0..0xFFFF`, a load integer outside `0..MISSING-1`, or a load float that is
    NaN or beyond the float32 range."""
    load = sample.load
    body = _BODY.pack(
        MAGIC,
        VERSION,
        0,
        _fits("seq", sample.seq, 2**64 - 1),
        sample.at,
        *(_float32(value) for value in (load.load1, load.cpu_some10, load.mem_some10, load.mem_some60, load.mem_full10, load.io_some10)),
        _integer("mem_available_mb", load.mem_available_mb),
        _integer("swap_used_mb", load.swap_used_mb),
        _fits("agents_running", sample.agents_running, 0xFFFF),
        _fits("gates_running", sample.gates_running, 0xFFFF),
        0,
    )
    return body + zlib.crc32(body).to_bytes(4, "little")


def read_ring(data: bytes) -> RingRead:
    """The samples of the whole ring file `data`, by ascending `seq`, and whether the ring is damaged. `b""` is an
    empty ring; any other length than `RING_RECORDS * RECORD.size` is damage with no sample. A record is empty (all
    zero bytes), valid (magic, version and CRC right, and at `offset_of` its own `seq`), or bad. A bad record at
    `offset_of(newest seq + 1)` is a write in flight and is skipped; any other bad record is damage, and the valid
    samples are still listed. Never raises."""
    if not data:
        return RingRead((), False)
    if len(data) != RING_RECORDS * RECORD.size:
        return RingRead((), True)
    samples: list[Sample] = []
    bad: list[int] = []
    for place in range(RING_RECORDS):
        record = data[place * RECORD.size : (place + 1) * RECORD.size]
        if record == _EMPTY:
            continue
        sample = _decode(record, place)
        if sample is None:
            bad.append(place * RECORD.size)
        else:
            samples.append(sample)
    samples.sort(key=lambda each: each.seq)
    in_flight = offset_of(samples[-1].seq + 1) if samples else None
    return RingRead(tuple(samples), any(offset != in_flight for offset in bad))


def _decode(record: bytes, place: int) -> Sample | None:
    magic, version, _flags, seq, at, *floats, available, swap, agents, gates, _reserved, crc = RECORD.unpack(record)
    if magic != MAGIC or version != VERSION or crc != zlib.crc32(record[: _BODY.size]) or offset_of(seq) != place * RECORD.size:
        return None
    values = [None if math.isnan(value) else value for value in floats]
    load = HostLoad(*values, None if available == MISSING else available, None if swap == MISSING else swap)
    return Sample(seq=seq, at=at, load=load, agents_running=agents, gates_running=gates)


def _fits(name: str, value: int, top: int) -> int:
    if not 0 <= value <= top:
        raise ValueError(f"{name} {value} does not fit 0..{top}")
    return value


def _integer(name: str, value: int | None) -> int:
    return MISSING if value is None else _fits(name, value, MISSING - 1)


def _float32(value: float | None) -> float:
    if value is None:
        return math.nan
    if math.isnan(value):
        raise ValueError("a load value is NaN, which reads back as missing")
    try:
        _FLOAT32.pack(value)
    except OverflowError:
        raise ValueError(f"the load value {value} is beyond the float32 range") from None
    return value
```

How it meets the spec:
- `_BODY` is `RECORD` without its last `I`: the 60 bytes the CRC covers. `pack` appends `zlib.crc32(body)` little-endian,
  which equals what `RECORD` would put in field 17.
- `_fits` refuses an integer outside `0..top`. `_integer` maps `None` to `MISSING` and refuses `MISSING` itself as a real
  value (`top = MISSING - 1`). `_float32` maps `None` to NaN, refuses a real NaN, and turns struct's `OverflowError` for
  a value beyond float32 into `ValueError`.
- `read_ring` collects the byte offsets of bad records. `in_flight` is `offset_of(newest seq + 1)`, or `None` when there
  is no valid record, so then every bad record is damage (decision 6.2). The samples are sorted by `seq`, never by place.
- `read_ring` never raises: with exactly 15360 bytes every 64-byte slice unpacks, and no other length reaches the
  decoder.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_ring_codec.py`
Expected: `32 passed`.

- [ ] **Step 6: Run ruff and xarch**

Run, one after the other:

```
uv run ruff check
uv run xarch check --strict
```

Expected: ruff `All checks passed!`; xarch exits 0 with no `strict:` finding line. If xarch reports `sample.py` as
reached by no test, create `tests/modules/resources/domain/test_sample.py` as that finding's `fix:` line says (spec
section 2). In the trial run of this plan it did not: `test_ring_codec.py` reaches `sample.py`. If xarch reports
`no-comments`, a `#` comment slipped in: remove it. Fix the code, never the guard or
`architecture/unlit/unlit.yaml`. Do **not** run `uv run pytest -q -n 4` or any folder: the verify step runs the gate.

Check the size: `git status --short` shows the three new files; `wc -l` on them is about 23 + 111 + 160 lines.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/resources/domain/sample.py \
        unlit/modules/resources/application/logic/ring_codec.py \
        tests/modules/resources/application/logic/test_ring_codec.py
git commit -m "feat(resources): the fixed record of the sample ring, with a checksum"
```

If the hooks of this run require a `Plan-Hash` trailer on hand commits, add the trailer the run's brief names.
<!-- task-pipeline: validated -->
