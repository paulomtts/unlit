import tomllib

from unlit.modules.profile.application.logic.starter import starter_text
from unlit.modules.profile.domain.published import Profile


def test_the_starter_is_a_valid_profile_with_the_defaults():
    assert Profile.from_document(tomllib.loads(starter_text())) == Profile.from_document({})
