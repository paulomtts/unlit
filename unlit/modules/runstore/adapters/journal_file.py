import json

from unlit.infra.files import LocalFiles
from unlit.modules.runstore.domain.errors import CorruptJournalError, MissingJournalError
from unlit.modules.runstore.domain.journal import JournalLine
from unlit.modules.runstore.domain.store_layout import StoreLayout


class JournalFile:
    """A reader of one run's journal file, `runs/<run_id>/journal.jsonl` under the layout's data folder, as an older
    `unlit` wrote it. The file is read, never changed.

    Constructing one creates nothing and reads nothing, so a missing, torn or corrupt file raises only from `read`.

    A line whose `event` is a string this version's `EventKind` does not list is skipped; it must still carry a positive
    `seq`, and everything else on it is ignored. Any other line is validated strictly as a `JournalLine`, so a missing or
    non-string `event`, a non-object line, or an unknown envelope key on a known event raises `pydantic.ValidationError`.
    Blank lines are skipped: a crash between the write and the flush could leave one. Anything else that is not JSON is
    an error naming the line. With `ignore_torn_tail`, a final line that is not JSON and has no trailing newline, an
    append cut short, is skipped; a non-JSON line that is newline-terminated, or that is not the last, is still
    `CorruptJournalError`. A line ends only at a newline.
    """

    def __init__(self, layout: StoreLayout, files: LocalFiles, run_id: str) -> None:
        self.run_id = run_id
        self.path = layout.journal_path(run_id)
        self._files = files

    def read(self, *, ignore_torn_tail: bool = False) -> list[JournalLine]:
        """Every line whose event this version knows, validated, in `seq` order.

        No file raises `MissingJournalError`; bytes that are not UTF-8 raise `UnicodeDecodeError`. Lines end at `\\n`
        only and are numbered from 1; a blank one is skipped. A line that is not JSON raises `CorruptJournalError`
        naming `path:number:`, unless `ignore_torn_tail` is set and it is the last line with no `\\n`, which is skipped.
        A line whose `event` is an unknown string is skipped; any other invalid line raises `pydantic.ValidationError`.
        Unknown keys inside a known line's `payload` pass through untouched.
        """
        text = self._files.read_text(self.path)
        if text is None:
            raise MissingJournalError(f"no journal for run {self.run_id!r} at {self.path}")
        pieces = text.split("\n")
        texts = [piece + "\n" for piece in pieces[:-1]]
        if pieces[-1]:
            texts.append(pieces[-1])
        lines: list[JournalLine] = []
        for number, piece in enumerate(texts, start=1):
            line = self._decoded(piece, number, torn=ignore_torn_tail and number == len(texts) and not piece.endswith("\n"))
            if line is not None:
                lines.append(line)
        return sorted(lines, key=lambda line: line.seq)

    def _decoded(self, piece: str, number: int, *, torn: bool) -> JournalLine | None:
        if not piece.strip():
            return None
        try:
            record = json.loads(piece)
        except json.JSONDecodeError as error:
            if torn:
                return None
            raise CorruptJournalError(f"{self.path}:{number}: line is not JSON: {error}") from error
        return JournalLine.from_record(record)
