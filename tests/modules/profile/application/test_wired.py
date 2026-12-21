"""The rig: `wired` writes the test's profile documents and prompts into the sandbox, and nothing outside it."""
import tomllib
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.profile.application.wired import wired

P = REPO / "unlit.toml"

_AWKWARD = {
    "version": 1,
    "a.b": {"": "empty key", "with space": True, "off": False},
    "run": {"max_concurrent": -3, "base_branch": "say \"hi\"\\ now\n\ttab é ü 你 \x01 \x7f"},
    "workflow": {"quick": {"remove": ["spec", "plan"], "steps": []}, "empty": {}},
}


@pytest.mark.parametrize("document", [
    pytest.param({}, id="the empty mapping is an empty file"),
    pytest.param(_AWKWARD, id="nested tables, ints, bools, lists and awkward strings and keys"),
])
def test_a_document_is_written_as_toml_that_reads_back_equal(document):
    wired({P: document})
    assert tomllib.loads(P.read_text(encoding="utf-8")) == document


def test_a_text_is_written_byte_for_byte_and_the_repository_exists():
    text = "line 3: expected a value\r\né"
    wired({P: text}, {REPO / ".unlit/p.md": "Be brief.\n"})
    assert REPO.is_dir()
    assert P.read_bytes() == text.encode("utf-8")
    assert (REPO / ".unlit/p.md").read_bytes() == b"Be brief.\n"


@pytest.mark.parametrize("value", [
    pytest.param(1.5, id="a float"),
    pytest.param(None, id="none"),
])
def test_a_value_the_writer_cannot_write_raises_type_error(value):
    with pytest.raises(TypeError):
        wired({P: {"run": {"x": value}}})


@pytest.mark.parametrize("files, prompts", [
    pytest.param({Path("unlit.toml"): {}}, None, id="a relative profile path"),
    pytest.param({SANDBOX.parent / "elsewhere.toml": {}}, None, id="a profile path beside the sandbox"),
    pytest.param(None, {SANDBOX.parent / "elsewhere.md": "x"}, id="a prompt path beside the sandbox"),
    pytest.param({SANDBOX / ".." / "elsewhere.toml": {}}, None, id="a profile path that climbs out of the sandbox"),
])
def test_a_path_outside_the_sandbox_is_refused(files, prompts):
    with pytest.raises(ValueError, match="writes only under the sandbox"):
        wired(files, prompts)
    assert not (SANDBOX.parent / "elsewhere.toml").exists()
    assert not (SANDBOX.parent / "elsewhere.md").exists()
