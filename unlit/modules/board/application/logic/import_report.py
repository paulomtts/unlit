from collections.abc import Collection, Sequence

from unlit.modules.board.domain.incoming import IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import ImportedProject, ImportReport, ProjectRecord, Removed, Replacement

_NOTHING = Removed(0, 0, 0, 0)


def import_report(placed: Sequence[PlacedEntry], replacements: Sequence[Replacement], stored: Sequence[ProjectRecord],
                  known: Collection[str]) -> ImportReport:
    """The report of an import that wrote `placed`: one line per entry, in order, naming its target as `stored`, the
    registry's records after the import, has it, whether the import registered it, its counts (`imported` being cards,
    issues and documents) and what it removed, its replacement's `removed` among `replacements` or all zero; the sums of
    the lines; and how many blocker ids and reference targets of every entry, each occurrence once, are not among
    `known`, the ids of every entity after the import."""
    removed = {replacement.project.id: replacement.removed for replacement in replacements}
    records = {record.id: record for record in stored}
    lines = tuple(_line(records[item.target.id], item, removed.get(item.target.id, _NOTHING)) for item in placed)
    targets = [target for item in placed for target in _targets(item.entry)]
    return ImportReport(sum(line.imported for line in lines), sum(line.cards for line in lines), sum(line.issues for line in lines),
                        sum(line.documents for line in lines), sum(line.comments for line in lines), lines,
                        sum(1 for target in targets if target not in known))


def _line(record: ProjectRecord, item: PlacedEntry, removed: Removed) -> ImportedProject:
    entry = item.entry
    cards, issues, documents = len(entry.cards), len(entry.issues), len(entry.documents)
    return ImportedProject(record, item.registered, cards + issues + documents, cards, issues, documents, len(entry.comments), removed)


def _targets(entry: IncomingEntry) -> tuple[str, ...]:
    return (*(blocker_id for item in entry.cards for blocker_id in item.blocked_by), *(ref.dst_id for ref in entry.refs))
