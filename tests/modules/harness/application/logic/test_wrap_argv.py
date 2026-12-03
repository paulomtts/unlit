import re

import pytest

from unlit.modules.harness.application.logic.wrap_argv import wrap_argv
from unlit.modules.harness.domain.errors import UnsupportedLauncherError

BWRAP_FORM = [
    "bwrap", "--bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "--unshare-pid", "--die-with-parent",
    "--new-session",
]
UNSHARE_FORM = ["unshare", "--user", "--map-root-user", "--pid", "--fork", "--mount-proc"]

EMPTY_ARGV = "launcher argv is empty: there is no program to run"

AWKWARD = ["claude", "-p", "--weird value", "it's \"quoted\"", ""]


@pytest.mark.parametrize("mode, argv, wrapped", [
    pytest.param("bwrap", ["claude", "-p", "hi"], [*BWRAP_FORM, "claude", "-p", "hi"], id="bwrap"),
    pytest.param("unshare", ["claude", "-p", "hi"], [*UNSHARE_FORM, "claude", "-p", "hi"], id="unshare"),
    pytest.param("direct", ["claude", "-p", "hi"], ["claude", "-p", "hi"], id="direct"),
])
def test_wrap_argv(mode, argv, wrapped):
    assert wrap_argv(mode, argv) == wrapped


def test_direct_gives_an_equal_new_list():
    argv = ["claude", "-p", "hi"]

    wrapped = wrap_argv("direct", argv)

    assert (wrapped == argv, wrapped is argv) == (True, False)


@pytest.mark.parametrize("mode", [
    pytest.param("direct", id="direct"),
    pytest.param("bwrap", id="bwrap"),
    pytest.param("unshare", id="unshare"),
])
def test_the_input_argv_is_not_changed(mode):
    argv = ["claude", "-p", "hi"]

    wrap_argv(mode, argv)

    assert argv == ["claude", "-p", "hi"]


@pytest.mark.parametrize("mode, prefix", [
    pytest.param("direct", [], id="direct"),
    pytest.param("bwrap", BWRAP_FORM, id="bwrap"),
    pytest.param("unshare", UNSHARE_FORM, id="unshare"),
])
def test_awkward_elements_pass_through_one_for_one(mode, prefix):
    assert wrap_argv(mode, list(AWKWARD)) == [*prefix, *AWKWARD]


@pytest.mark.parametrize("mode", [
    pytest.param("direct", id="direct"),
    pytest.param("bwrap", id="bwrap"),
    pytest.param("unshare", id="unshare"),
    pytest.param("container", id="container"),
    pytest.param("docker", id="docker"),
])
def test_an_empty_argv_is_refused_first_whatever_the_mode(mode):
    with pytest.raises(ValueError, match=f"^{re.escape(EMPTY_ARGV)}$"):
        wrap_argv(mode, [])


@pytest.mark.parametrize("mode, reason, message", [
    pytest.param(
        "container",
        "is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare",
        "launcher 'container': is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare",
        id="container-is-a-seam",
    ),
    pytest.param(
        "docker",
        "not a launcher mode; the modes are direct, bwrap, unshare and container",
        "launcher 'docker': not a launcher mode; the modes are direct, bwrap, unshare and container",
        id="docker-is-unknown",
    ),
])
def test_a_mode_that_cannot_run_is_refused(mode, reason, message):
    with pytest.raises(UnsupportedLauncherError) as raised:
        wrap_argv(mode, ["claude"])

    assert (raised.value.kind, raised.value.reason, str(raised.value)) == (mode, reason, message)
