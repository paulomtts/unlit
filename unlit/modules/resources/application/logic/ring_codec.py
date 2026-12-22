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
