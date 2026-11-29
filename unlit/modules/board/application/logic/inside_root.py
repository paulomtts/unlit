from pathlib import Path

from unlit.modules.board.domain.errors import PathOutsideProject


def require_inside(shown: str, candidate: Path, root: Path) -> None:
    """Nothing when the real path `candidate` is the real path `root` or under it; otherwise `PathOutsideProject` naming
    `shown`, the path as the user typed it or the store holds it, and `root`."""
    if not candidate.is_relative_to(root):
        raise PathOutsideProject(shown, str(root))
