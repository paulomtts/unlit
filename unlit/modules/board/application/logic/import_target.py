from collections.abc import Sequence

from unlit.modules.board.domain.published import Owner, ProjectRecord


def import_target(owner: Owner | None, registered: Sequence[ProjectRecord], recorded: ProjectRecord, cwd: str,
                  fresh: str) -> tuple[ProjectRecord, bool]:
    """Where an entry recorded as `recorded` lands, and whether the import registers it: the `registered` record of
    `owner`, the project of the working directory, when there is one; otherwise a new project at `cwd` with the
    recorded name and `created_at`, and the recorded id unless a registered project has it, then `fresh`."""
    if owner is not None:
        return next(record for record in registered if record.id == owner.id), False
    taken = any(record.id == recorded.id for record in registered)
    return ProjectRecord(id=fresh if taken else recorded.id, name=recorded.name, root_path=cwd, created_at=recorded.created_at), True
