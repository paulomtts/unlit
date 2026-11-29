from unlit.modules.board.domain.errors import NoCurrentProject
from unlit.modules.board.domain.published import Owner


def required_project(start: str, found: Owner | None) -> Owner:
    """`found`, the project the folder `start` belongs to; when it is `None`, `NoCurrentProject` naming `start`."""
    if found is None:
        raise NoCurrentProject(start)
    return found
