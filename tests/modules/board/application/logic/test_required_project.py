import pytest

from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.domain.errors import NoCurrentProject
from unlit.modules.board.domain.published import Owner

HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")


def test_a_project_found_is_the_current_one():
    assert required_project("/r/home/sub", HOME) == HOME


@pytest.mark.parametrize("start", [
    pytest.param("/elsewhere", id="a folder outside every project"),
    pytest.param("", id="an empty start is named as it is"),
])
def test_no_project_found_raises_naming_the_start(start):
    with pytest.raises(NoCurrentProject) as raised:
        required_project(start, None)
    assert raised.value.start == start
