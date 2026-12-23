from pathlib import Path

import pytest

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings, forget_verify_json


def _filled(value: str, tmp: Path) -> str:
    return value.replace("{tmp}", str(tmp))


@pytest.mark.parametrize("env, expected", [
    pytest.param({"XDG_DATA_HOME": "{tmp}/xdg", "HOME": "{tmp}/home"}, "{tmp}/xdg/unlit",
                 id="the data folder is under XDG_DATA_HOME"),
    pytest.param({"HOME": "{tmp}/home"}, "{tmp}/home/.local/share/unlit",
                 id="without XDG_DATA_HOME the data folder is under HOME"),
    pytest.param({"XDG_DATA_HOME": "", "HOME": "{tmp}/home"}, "{tmp}/home/.local/share/unlit",
                 id="an empty XDG_DATA_HOME counts as unset"),
    pytest.param({"XDG_DATA_HOME": "rel"}, "rel/unlit",
                 id="a relative XDG_DATA_HOME is used as given"),
    pytest.param({"XDG_DATA_HOME": "~/xdg"}, "~/xdg/unlit",
                 id="a tilde in XDG_DATA_HOME is not expanded"),
    pytest.param({"XDG_DATA_HOME": "{tmp}/xdg"}, "{tmp}/xdg/unlit",
                 id="XDG_DATA_HOME wins even without HOME"),
])
def test_the_data_folder(tmp_path: Path, env, expected):
    filled = {key: _filled(value, tmp_path) for key, value in env.items()}
    assert Settings.from_env(filled).data_dir == Path(_filled(expected, tmp_path))


@pytest.mark.parametrize("env", [
    pytest.param({}, id="neither XDG_DATA_HOME nor HOME fails on HOME"),
    pytest.param({"XDG_DATA_HOME": ""}, id="an empty XDG_DATA_HOME without HOME fails on HOME"),
])
def test_without_a_data_folder_the_settings_fail_on_home(env):
    with pytest.raises(KeyError) as raised:
        Settings.from_env(env)
    assert raised.value.args[0] == "HOME"


@pytest.mark.parametrize("env, author", [
    pytest.param({}, None, id="no author variable at all"),
    pytest.param({"UNLIT_AUTHOR": "u"}, "u", id="UNLIT_AUTHOR"),
    pytest.param({"UNLIT_AUTHOR": "u", "BRD_AUTHOR": "b"}, "u", id="UNLIT_AUTHOR before BRD_AUTHOR"),
    pytest.param({"BRD_AUTHOR": "b", "USER": "x"}, "b", id="BRD_AUTHOR before the login name (brd test_cli_social.py:23)"),
    pytest.param({"UNLIT_AUTHOR": "", "BRD_AUTHOR": "b"}, "b", id="an empty UNLIT_AUTHOR counts as unset"),
    pytest.param({"LOGNAME": "l", "USER": "x"}, "l", id="LOGNAME before USER, getpass's order"),
    pytest.param({"USER": "x"}, "x", id="USER"),
    pytest.param({"LNAME": "n"}, "n", id="LNAME"),
    pytest.param({"USERNAME": "w"}, "w", id="USERNAME"),
    pytest.param({"LOGNAME": "", "USER": "x"}, "x", id="an empty LOGNAME counts as unset"),
])
def test_the_default_comment_author(env, author):
    assert Settings.from_env({"XDG_DATA_HOME": "x", **env}).author == author


def test_building_the_settings_and_the_app_creates_nothing(tmp_path: Path):
    build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "xdg")}))
    assert not (tmp_path / "xdg").exists()


def test_the_app_carries_the_settings_it_was_built_from(settings):
    assert build_app(settings).settings is settings


@pytest.mark.parametrize("env, verify_json", [
    pytest.param({}, None, id="unset"),
    pytest.param({"UNLIT_VERIFY_JSON": '["uv run pytest"]'}, '["uv run pytest"]', id="as-given"),
    pytest.param({"UNLIT_VERIFY_JSON": ""}, "", id="an-empty-value-is-kept"),
    pytest.param({"UNLIT_VERIFY_JSON": "not json"}, "not json", id="not-checked-here"),
])
def test_the_verify_json_is_read_as_given_and_nothing_is_changed(env, verify_json):
    given = {"XDG_DATA_HOME": "x", **env}

    assert (Settings.from_env(given).verify_json, given) == (verify_json, {"XDG_DATA_HOME": "x", **env})


@pytest.mark.parametrize("env, left", [
    pytest.param({"UNLIT_VERIFY_JSON": "[]", "HOME": "/h"}, {"HOME": "/h"}, id="removed"),
    pytest.param({"UNLIT_VERIFY_JSON": "", "HOME": "/h"}, {"HOME": "/h"}, id="an-empty-value-is-removed"),
    pytest.param({"HOME": "/h"}, {"HOME": "/h"}, id="unset"),
])
def test_forget_verify_json_removes_only_the_variable(env, left):
    forget_verify_json(env)

    assert env == left


def test_the_app_hands_on_the_verify_json(tmp_path: Path):
    settings = Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "xdg"), "UNLIT_VERIFY_JSON": '["a"]'})

    assert build_app(settings).verify_json == '["a"]'


@pytest.mark.parametrize("env, resources", [
    pytest.param({}, True, id="no variable is on"),
    pytest.param({"UNLIT_RESOURCES": "off"}, False, id="off is off"),
    pytest.param({"UNLIT_RESOURCES": "OFF"}, True, id="OFF is on"),
    pytest.param({"UNLIT_RESOURCES": ""}, True, id="an empty value is on"),
    pytest.param({"UNLIT_RESOURCES": "on"}, True, id="on is on"),
])
def test_the_resource_governor_switch(env, resources):
    assert Settings.from_env({"XDG_DATA_HOME": "x", **env}).resources is resources


@pytest.mark.parametrize("env, config_dir", [
    pytest.param({"XDG_CONFIG_HOME": "{tmp}/cfg", "HOME": "{tmp}/home"}, "{tmp}/cfg/unlit", id="under XDG_CONFIG_HOME"),
    pytest.param({"HOME": "{tmp}/home"}, "{tmp}/home/.config/unlit", id="without XDG_CONFIG_HOME under HOME/.config"),
    pytest.param({"XDG_CONFIG_HOME": "", "HOME": "{tmp}/home"}, "{tmp}/home/.config/unlit",
                 id="an empty XDG_CONFIG_HOME counts as unset"),
    pytest.param({"XDG_DATA_HOME": "{tmp}/xdg"}, None, id="neither is None"),
])
def test_the_config_folder(tmp_path: Path, env, config_dir):
    filled = {key: _filled(value, tmp_path) for key, value in env.items()}
    expected = None if config_dir is None else Path(_filled(config_dir, tmp_path))

    assert Settings.from_env(filled).config_dir == expected


@pytest.mark.parametrize("env, temp_dir", [
    pytest.param({"TMPDIR": "{tmp}/t"}, "{tmp}/t", id="TMPDIR when set"),
    pytest.param({}, "/tmp", id="without TMPDIR it is /tmp"),
    pytest.param({"TMPDIR": ""}, "/tmp", id="an empty TMPDIR counts as unset"),
])
def test_the_temp_folder_and_the_host_root(tmp_path: Path, env, temp_dir):
    filled = {"XDG_DATA_HOME": "x", **{key: _filled(value, tmp_path) for key, value in env.items()}}
    settings = Settings.from_env(filled)

    assert (settings.temp_dir, settings.host_root) == (Path(_filled(temp_dir, tmp_path)), Path("/"))
