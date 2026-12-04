from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Protocol

from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.comment_row import CommentRow
from unlit.modules.runstore.domain.lease_row import LeaseRow


class RunReads(Protocol):
    """Reads of the run records, any process's, with no hold. `root` is a located repository folder. A missing
    database is read as empty and never created; no read writes, takes a lease or creates a project."""

    def load_run(self, root: Path, run_id: str) -> Mapping[str, Any] | None:
        """The run `run_id` of `root`'s project as its projection holds it, as `Run.model_dump(mode="json")` gives it;
        `None` when the project has no such run."""
        ...

    def recorded_run(self, run_id: str) -> Mapping[str, Any]:
        """The run `run_id` as its node events replay to, never the projection, as `Run.model_dump(mode="json")` gives
        it. `JournalError` when it has no event; a replay's own error propagates."""
        ...

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> Checkpoint | None:
        """The newest open checkpoint of `card_id` under `workflow`, across every run, or `None`."""
        ...

    def latest_run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool) -> Checkpoint | None:
        """The highest-`seq` checkpoint of `card_id` in the run `run_id`, of reason `turn` only with `turn_only`, or
        `None`; an unknown run is `None`."""
        ...

    def checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]:
        """Each `(card_id, workflow)` with a checkpoint under `run_id`, once, ordered by card then workflow."""
        ...

    def live_claim(
        self, root: Path, keys: Sequence[str], excluding: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> tuple[str, LeaseRow] | None:
        """The first key of `keys` another run of `root`'s project holds under a lease `is_live` judges live, with that
        lease; the rows of `excluding` are never a conflict; `None` when no key is so held or the project is unknown."""
        ...

    def live_lease(self, run_id: str, is_live: Callable[[LeaseRow], bool]) -> LeaseRow | None:
        """The lease of `run_id` when `is_live` judges it live, else `None`."""
        ...

    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[CommentRow]:
        """Every `pending` comment, oldest first; `run_id` and `card_ids` narrow and AND, an empty `card_ids` matching
        nothing."""
        ...
