import pytest

from unlit.modules.resources.domain.errors import MachineConfigError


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
