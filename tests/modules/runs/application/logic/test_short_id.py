import pytest

from unlit.modules.runs.application.logic.short_id import short_id


def test_short_id_is_first_eight_hex_chars_dashes_ignored():
    assert short_id("a32af745-15ef-45cd-b52c-64c19ae82c17") == "a32af745"


def test_short_id_lowercases_an_uppercase_uuid():
    assert short_id("A32AF745-15EF-45CD-B52C-64C19AE82C17") == "a32af745"


@pytest.mark.parametrize("bad", [
    pytest.param("", id="an empty string is not a card id"),
    pytest.param(None, id="none is not a card id"),
    pytest.param("nope", id="a word is not a card id"),
    pytest.param(12345678, id="an eight-digit int is not a card id"),
    pytest.param(1234567890123456, id="a sixteen-digit int is not a card id"),
    pytest.param("a32af745", id="eight hex digits are not a card id"),
    pytest.param("deadbeefdeadbeef", id="sixteen hex digits are not a card id"),
    pytest.param({}, id="a dict is not a card id"),
])
def test_short_id_rejects_anything_that_is_not_a_card_id(bad):
    with pytest.raises(ValueError, match="not a card id"):
        short_id(bad)


def test_short_id_of_a_dashless_uuid_is_its_first_eight_hex_chars():
    assert short_id("A32AF74515EF45CDB52C64C19AE82C17") == "a32af745"


@pytest.mark.parametrize("bad, message", [
    pytest.param("nope", "not a card id: 'nope'", id="a refused string is named by its repr"),
    pytest.param(None, "not a card id: None", id="a refused none is named as None"),
])
def test_short_id_names_the_refused_value_in_its_message(bad, message):
    with pytest.raises(ValueError, match="not a card id") as caught:
        short_id(bad)
    assert str(caught.value) == message
