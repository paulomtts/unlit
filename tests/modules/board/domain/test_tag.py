import pytest

from unlit.modules.board.domain.errors import InvalidTag
from unlit.modules.board.domain.tag import Tag


@pytest.mark.parametrize("raw, value", [
    pytest.param("Design", "design", id="lower-cased (brd test_tags.py:9)"),
    pytest.param("#design/parser", "design/parser", id="one leading # dropped, a slash kept (brd test_tags.py:10)"),
    pytest.param(" wip-2_x ", "wip-2_x", id="stripped, a dash and an underscore kept (brd test_tags.py:11)"),
    pytest.param("#WIP", "wip", id="the # dropped, then lower-cased (brd test_tags.py:12)"),
    pytest.param("0", "0", id="one digit"),
    pytest.param("a/b-c_d", "a/b-c_d", id="every allowed mark after the first character"),
    pytest.param("K", "k", id="the Kelvin sign lower-cases to an ascii k (str.lower, ported)"),
    pytest.param(" #x", "x", id="a # after stripped whitespace is dropped (ported)"),
])
def test_a_tag_is_stripped_of_one_hash_and_lower_cased(raw, value):
    assert Tag(raw).value == value


@pytest.mark.parametrize("raw", [
    pytest.param("", id="empty (brd test_tags.py:15)"),
    pytest.param("#", id="a hash alone (brd test_tags.py:16)"),
    pytest.param("##x", id="only one hash is dropped (brd test_tags.py:19)"),
    pytest.param("-lead", id="a leading dash (brd test_tags.py:17)"),
    pytest.param("_x", id="a leading underscore"),
    pytest.param("/x", id="a leading slash"),
    pytest.param("has space", id="a space inside (brd test_tags.py:18)"),
    pytest.param("émoji", id="a non-ascii letter"),
    pytest.param("a.b", id="a dot"),
    pytest.param("a\tb", id="a tab inside"),
])
def test_a_refused_tag_raises_carrying_the_raw_value(raw):
    with pytest.raises(InvalidTag) as raised:
        Tag(raw)
    assert raised.value.tag == raw


def test_the_raw_value_is_kept_as_typed_not_normalised():
    with pytest.raises(InvalidTag) as raised:
        Tag(" Bad Tag ")
    assert (raised.value.tag, raised.value.args) == (" Bad Tag ", (" Bad Tag ",))
