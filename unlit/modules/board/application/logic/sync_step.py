def sync_step(new_hash: str | None, backup_present: bool, stored_hash: str) -> tuple[str, bool, bool]:
    """What syncing a document does, from the hash of its source (`None` when the source is no file), whether its backup
    is present, and the hash stored: its state, whether to rewrite the backup from the source, and whether to store the
    new hash. No source reads `missing` with a backup and `lost` without; a source with the stored hash and a backup
    reads `ok`; any other source reads `updated`, rewrites the backup, and stores its hash when it differs."""
    if new_hash is None:
        return ("missing" if backup_present else "lost"), False, False
    if new_hash == stored_hash and backup_present:
        return "ok", False, False
    return "updated", True, new_hash != stored_hash
