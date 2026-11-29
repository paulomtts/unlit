from unlit.modules.board.domain.errors import RestoreConflict


def restore_step(source_path: str, source_hash: str | None, stored_hash: str, force: bool) -> bool:
    """Whether restoring the document whose source is `source_path` writes its backup there, from the hash of that
    source (`None` when it is no file), the hash stored and `force`: no source is written; a source with the stored
    hash is not; any other source is written with `force`, and without it is `RestoreConflict` naming `source_path`."""
    if source_hash is None:
        return True
    if source_hash == stored_hash:
        return False
    if not force:
        raise RestoreConflict(source_path)
    return True
