import pytest

from unlit.modules.resources.domain.errors import MachineConfigError, SlotLineUnavailable, SlotLocksUnavailable


@pytest.mark.parametrize("problems, text", [
    pytest.param((("resources.mode", 'must be "adaptive" or "fixed"'), ("resources.extra", "is not a known key")),
                 '/c/config.toml: resources.mode: must be "adaptive" or "fixed"',
                 id="the refusal names the file and the first key"),
    pytest.param((("", "is not TOML: Invalid value (at end of document)"),),
                 "/c/config.toml: is not TOML: Invalid value (at end of document)",
                 id="an empty key names only the file"),
])
def test_the_refusal_names_the_file_and_the_first_key(problems, text):
    assert MachineConfigError(problems).at("/c/config.toml") == text


def test_an_error_without_a_problem_is_refused():
    with pytest.raises(ValueError, match="at least one problem"):
        MachineConfigError(())


def test_a_line_error_carries_its_text():
    error = SlotLineUnavailable("no room")

    assert (error.text, str(error)) == ("no room", "no room")
    assert isinstance(error, Exception)
    assert not isinstance(error, SlotLocksUnavailable)
    assert not issubclass(SlotLocksUnavailable, SlotLineUnavailable)
