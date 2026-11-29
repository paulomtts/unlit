import hashlib

import pytest

from unlit.modules.board.application.logic.document_content import content_hash, decoded


@pytest.mark.parametrize("data", [
    pytest.param(b"# Notes\n", id="utf-8 text"),
    pytest.param(b"ok \xff\xfe", id="invalid utf-8: the raw bytes are hashed (brd test_documents.py:120)"),
    pytest.param(b"", id="an empty file"),
])
def test_the_hash_is_the_lowercase_hex_sha256_of_the_bytes(data):
    assert content_hash(data) == hashlib.sha256(data).hexdigest()


@pytest.mark.parametrize("data, text", [
    pytest.param(b"# Notes\n", "# Notes\n", id="utf-8 as it is, the trailing newline kept"),
    pytest.param(b"ok \xff\xfe", "ok ��", id="invalid sequences replaced by U+FFFD (brd test_documents.py:120)"),
    pytest.param("café ✓".encode(), "café ✓", id="non-ascii text"),
    pytest.param(b"", "", id="an empty file is empty text"),
])
def test_the_text_is_the_bytes_read_as_utf8_with_invalid_sequences_replaced(data, text):
    assert decoded(data) == text
