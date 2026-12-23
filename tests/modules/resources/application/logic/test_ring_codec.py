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
