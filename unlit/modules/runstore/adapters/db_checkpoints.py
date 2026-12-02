import json
import sqlite3
from contextlib import AbstractContextManager, nullcontext
from datetime import datetime

from unlit.infra.sql.client import SqliteClient
from unlit.kernel.logic.canceled import CANCELED, LEGACY_CANCELED, is_canceled
from unlit.kernel.logic.iso import iso
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint, TurnFloor

_CHECKPOINT_SELECT = (
    "SELECT c.*, f.phase AS floor_phase, f.loop AS floor_loop, f.source_run AS floor_source_run, f.floor AS floor_floor"
    " FROM checkpoints c LEFT JOIN checkpoint_floors f ON f.run_id = c.run_id AND f.card_id = c.card_id AND f.seq = c.seq"
)
"""Every checkpoint reader's select: the row plus its floor, if it has one."""


class DbCheckpoints:
    """The `checkpoints` and `checkpoint_floors` rows of the run database: each saved turn of a subtask's agent, and the
    turn identity saved beside it.

    Every method works on the calling thread's connection, so inside a caller's `connect()` block it joins that
    transaction; none commits, rolls back or begins one. Called outside a caller's block, a write is rolled back when the
    block the call opens ends. A reader given `connection` runs its query on that connection instead: the client's
    connection is not opened, and the given one is neither committed, rolled back nor closed.
    """

    def __init__(self, store: SqliteClient) -> None:
        self._store = store

    def insert_checkpoint(
        self,
        run_id: str,
        card_id: str,
        *,
        project_id: int,
        workflow: str,
        digest: str,
        reason: str,
        agent: dict,
        saved_at: datetime,
        floor: TurnFloor | None = None,
    ) -> Checkpoint:
        """Insert the next checkpoint of `card_id` under `run_id`, and its floor if given, and return it.

        `seq` is 0 for the card's first row in the run and one past the highest after that, read on the same connection.
        Both rows carry `project_id`. Does not commit or roll back: an unknown `reason` or a negative floor raises
        `sqlite3.IntegrityError` from the table's `CHECK`, and the caller discards the transaction. `agent` in the result
        is the decoded JSON of the stored text.
        """
        text = json.dumps(agent, sort_keys=True)
        with self._store.connect() as connection:
            highest = connection.execute(
                "SELECT MAX(seq) FROM checkpoints WHERE run_id = ? AND card_id = ?", (run_id, card_id)
            ).fetchone()[0]
            seq = 0 if highest is None else highest + 1
            connection.execute(
                "INSERT INTO checkpoints (project_id, run_id, card_id, seq, workflow, digest, reason, agent, saved_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (project_id, run_id, card_id, seq, workflow, digest, reason, text, iso(saved_at)),
            )
            if floor is not None:
                connection.execute(
                    "INSERT INTO checkpoint_floors (project_id, run_id, card_id, seq, phase, loop, source_run, floor)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (project_id, run_id, card_id, seq, floor.phase, floor.loop, floor.source_run, floor.floor),
                )
        return Checkpoint(
            run_id=run_id,
            card_id=card_id,
            seq=seq,
            workflow=workflow,
            digest=digest,
            reason=reason,
            agent=json.loads(text),
            saved_at=saved_at,
            floor=floor,
        )

    def latest_checkpoint(self, run_id: str, card_id: str, *, connection: sqlite3.Connection | None = None) -> Checkpoint | None:
        """The highest-`seq` checkpoint of `card_id` in `run_id`, any reason, or `None`. Read-only; on `connection` when
        given."""
        return self._latest(run_id, card_id, "", connection)

    def latest_turn_checkpoint(
        self, run_id: str, card_id: str, *, connection: sqlite3.Connection | None = None
    ) -> Checkpoint | None:
        """The highest-`seq` `turn` checkpoint of `card_id` in `run_id`, or `None`. Read-only; on `connection` when
        given."""
        return self._latest(run_id, card_id, " AND c.reason = 'turn'", connection)

    def latest_open_checkpoint(
        self, card_id: str, workflow: str, *, connection: sqlite3.Connection | None = None
    ) -> Checkpoint | None:
        """The newest open checkpoint of `card_id` for `workflow`, across every run, or `None`. Read-only; on
        `connection` when given.

        The card's newest row in any run and any workflow decides first: if it is `done`, or it belongs to a run canceled
        in either spelling, the card is closed and this returns `None`. Otherwise it is the newest
        `turn`/`parked`/`escalated` row of `workflow` that does not belong to a run canceled in either spelling, or
        `None`. "Newest" is the latest `saved_at`, then the highest `seq`; a checkpoint whose run has no `runs` row is
        not canceled.
        """
        with self._reading(connection) as reading:
            newest = reading.execute(
                "SELECT c.reason, r.status FROM checkpoints c LEFT JOIN runs r ON r.id = c.run_id"
                " WHERE c.card_id = ? ORDER BY c.saved_at DESC, c.seq DESC LIMIT 1",
                (card_id,),
            ).fetchone()
            if newest is None or newest["reason"] == "done" or is_canceled(newest["status"]):
                return None
            row = reading.execute(
                _CHECKPOINT_SELECT + " WHERE c.card_id = ? AND c.workflow = ? AND c.reason IN ('turn', 'parked', 'escalated')"
                " AND c.run_id NOT IN (SELECT id FROM runs WHERE status IN (?, ?))"
                " ORDER BY c.saved_at DESC, c.seq DESC LIMIT 1",
                (card_id, workflow, CANCELED, LEGACY_CANCELED),
            ).fetchone()
        return None if row is None else _checkpoint_from_row(row)

    def checkpoint_cards(self, run_id: str, *, connection: sqlite3.Connection | None = None) -> list[tuple[str, str]]:
        """Every distinct `(card_id, workflow)` with a checkpoint row under `run_id`, any `reason` (`done` included),
        ordered by `card_id`, then `workflow`. Read-only; on `connection` when given."""
        with self._reading(connection) as reading:
            rows = reading.execute(
                "SELECT DISTINCT card_id, workflow FROM checkpoints WHERE run_id = ? ORDER BY card_id, workflow", (run_id,)
            ).fetchall()
        return [(row["card_id"], row["workflow"]) for row in rows]

    def _reading(self, connection: sqlite3.Connection | None) -> AbstractContextManager[sqlite3.Connection]:
        return self._store.connect() if connection is None else nullcontext(connection)

    def _latest(
        self, run_id: str, card_id: str, narrowing: str, connection: sqlite3.Connection | None
    ) -> Checkpoint | None:
        with self._reading(connection) as reading:
            row = reading.execute(
                _CHECKPOINT_SELECT + " WHERE c.run_id = ? AND c.card_id = ?" + narrowing + " ORDER BY c.seq DESC LIMIT 1",
                (run_id, card_id),
            ).fetchone()
        return None if row is None else _checkpoint_from_row(row)


def _checkpoint_from_row(row: sqlite3.Row) -> Checkpoint:
    floor = None
    if row["floor_phase"] is not None:
        floor = TurnFloor(
            phase=row["floor_phase"], loop=row["floor_loop"], source_run=row["floor_source_run"], floor=row["floor_floor"]
        )
    return Checkpoint(
        run_id=row["run_id"],
        card_id=row["card_id"],
        seq=row["seq"],
        workflow=row["workflow"],
        digest=row["digest"],
        reason=row["reason"],
        agent=json.loads(row["agent"]),
        saved_at=datetime.fromisoformat(row["saved_at"]),
        floor=floor,
    )
