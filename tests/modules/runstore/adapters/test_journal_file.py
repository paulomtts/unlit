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
