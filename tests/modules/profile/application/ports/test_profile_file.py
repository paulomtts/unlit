from pathlib import Path

import pytest

from tests.fakes.fake_profile_file import FakeProfileFile
from tests.modules.profile.prompt_contract import PROMPTS_READ, PROMPTS_REFUSED
from unlit.modules.profile.application.ports.profile_file import ProfileFile
from unlit.modules.profile.domain.errors import PromptUnreadable

ROOT = Path("/w/repo")


def _fake(prompts: dict[str, str]) -> ProfileFile:
    return FakeProfileFile(prompts={ROOT / relative: text for relative, text in prompts.items()})


@pytest.mark.parametrize("prompts, relative, text", PROMPTS_READ)
def test_the_fake_reads_a_prompt_as_the_adapter_does(prompts, relative, text):
    assert _fake(prompts).read_prompt(ROOT, relative) == text


@pytest.mark.parametrize("prompts, relative, message", PROMPTS_REFUSED)
def test_the_fake_refuses_a_prompt_as_the_adapter_does(prompts, relative, message):
    with pytest.raises(PromptUnreadable) as caught:
        _fake(prompts).read_prompt(ROOT, relative)
    assert caught.value.message == message
