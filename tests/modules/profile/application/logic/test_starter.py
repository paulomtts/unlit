import tomllib

from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.application.logic.starter import starter_text


def test_the_starter_is_a_valid_profile_with_the_defaults():
    assert read_profile(tomllib.loads(starter_text())) == read_profile({})
