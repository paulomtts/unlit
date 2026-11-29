from collections.abc import Collection

from unlit.modules.board.domain.incoming import IncomingEntry
from unlit.modules.board.domain.published import ImportedProject, ImportReport, ProjectRecord, Removed


def import_report(entry: IncomingEntry, stored: ProjectRecord, registered: bool, known: Collection[str]) -> ImportReport:
    """The report of importing `entry` into the project the registry stores as `stored`, `registered` saying whether
    the import registered it: its counts, `imported` being cards, issues and documents, nothing removed, and how many
    of its cards' blocker ids and its references' targets, each occurrence once, are not among `known`, the ids of
    every entity after the import."""
    cards, issues, documents, comments = len(entry.cards), len(entry.issues), len(entry.documents), len(entry.comments)
    imported = cards + issues + documents
    line = ImportedProject(stored, registered, imported, cards, issues, documents, comments, Removed(0, 0, 0, 0))
    targets = (*(blocker_id for item in entry.cards for blocker_id in item.blocked_by), *(ref.dst_id for ref in entry.refs))
    return ImportReport(imported, cards, issues, documents, comments, (line,), sum(1 for target in targets if target not in known))
