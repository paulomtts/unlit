from pathlib import Path

from unlit.modules.board.application.logic.inside_root import require_inside
from unlit.modules.board.domain.errors import NotMarkdown

_MARKDOWN = ".md"


def document_path(typed: Path, candidate: Path, root: Path) -> tuple[str, str]:
    """The `source_path` (relative to the real `root`, in POSIX form) and the stem of the real path `candidate`, the
    file the user typed as `typed`: `PathOutsideProject` when it is not under `root`, then `NotMarkdown` when its
    suffix, in any case, is not `.md`; both name `typed` as given."""
    require_inside(str(typed), candidate, root)
    if candidate.suffix.lower() != _MARKDOWN:
        raise NotMarkdown(str(typed))
    return candidate.relative_to(root).as_posix(), candidate.stem
