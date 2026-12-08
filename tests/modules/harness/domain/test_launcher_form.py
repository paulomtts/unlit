import pytest

from unlit.modules.harness.domain.errors import UnsupportedLauncherError
from unlit.modules.harness.domain.launcher_form import (
    BWRAP_PREFIX,
    SEAM_REASON,
    UNKNOWN_REASON,
    UNSHARE_PREFIX,
    LauncherForm,
)


def test_a_form_puts_its_prefix_before_a_new_list():
    argv = ["claude", "-p", "hi"]

    wrapped = LauncherForm(("x", "--y")).wrap(argv)

    assert (wrapped, wrapped is argv, argv) == (["x", "--y", "claude", "-p", "hi"], False, ["claude", "-p", "hi"])


@pytest.mark.parametrize("mode, prefix", [
    pytest.param("direct", (), id="direct"),
    pytest.param("bwrap", BWRAP_PREFIX, id="bwrap"),
    pytest.param("unshare", UNSHARE_PREFIX, id="unshare"),
])
def test_each_implemented_mode_has_its_form(mode, prefix):
    assert LauncherForm.of(mode) == LauncherForm(prefix)


@pytest.mark.parametrize("mode, constant, text", [
    pytest.param("container", SEAM_REASON,
                 "is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare",
                 id="container is a seam"),
    pytest.param("docker", UNKNOWN_REASON, "not a launcher mode; the modes are direct, bwrap, unshare and container",
                 id="docker is unknown"),
])
def test_a_mode_without_a_form_is_refused_naming_the_modes(mode, constant, text):
    with pytest.raises(UnsupportedLauncherError) as raised:
        LauncherForm.of(mode)

    assert (raised.value.reason, constant) == (text, text)
