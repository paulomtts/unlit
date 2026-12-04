from unlit.modules.runs.domain.errors import RunFlagError


def check_run_targets(
    *,
    card: str | None,
    milestone: str | None,
    story: str | None,
    board: bool,
    branch_prefix: str | None,
    dry_run: bool,
    detach: bool,
    max_concurrent: int | None,
) -> None:
    """Refuse a bad combination of `run`'s target flags as `RunFlagError(hint, message)`; `None` when it is fine.

    Checked in this order, the first that holds deciding: two targets given (`--board`, `--card`, `--milestone`,
    `--story`); no target; a blank `--milestone` or `--story`; no `--branch-prefix` without `--board`; a blank one with
    `--board`; `--detach` with `--dry-run`; `--dry-run` with `--card`; `max_concurrent` below 1; `max_concurrent` with
    `--card` or `--story`. A target is given when it is not `None`, `board` when it is `True`.
    """
    if board and card is not None:
        raise RunFlagError("'--board' / '--card'", "give --board or --card, not both")
    if board and milestone is not None:
        raise RunFlagError("'--board' / '--milestone'", "give --board or --milestone, not both")
    if card is not None and milestone is not None:
        raise RunFlagError("'--card' / '--milestone'", "give --card or --milestone, not both")
    if story is not None and board:
        raise RunFlagError("'--board' / '--story'", "give --board or --story, not both")
    if story is not None and card is not None:
        raise RunFlagError("'--card' / '--story'", "give --card or --story, not both")
    if story is not None and milestone is not None:
        raise RunFlagError("'--milestone' / '--story'", "give --milestone or --story, not both")
    if card is None and milestone is None and story is None and not board:
        raise RunFlagError(
            "'--card' / '--milestone' / '--story' / '--board'", "one of --card, --milestone, --story or --board is required",
        )
    if milestone is not None and not milestone.strip():
        raise RunFlagError("'--milestone'", "--milestone needs a card id or a title substring, not a blank string")
    if story is not None and not story.strip():
        raise RunFlagError("'--story'", "--story needs a card id or a title piece, not a blank string")
    if not board and branch_prefix is None:
        raise RunFlagError("'--branch-prefix'", "--branch-prefix is required with --card, --milestone or --story")
    if board and branch_prefix is not None and not branch_prefix.strip():
        raise RunFlagError("'--branch-prefix'", "--branch-prefix with --board needs a non-blank prefix, not a blank string")
    if detach and dry_run:
        raise RunFlagError("'--detach' / '--dry-run'", "--dry-run writes nothing and cannot be detached")
    if dry_run and card is not None:
        raise RunFlagError("'--dry-run'", "--dry-run previews a milestone and does not apply to --card")
    if max_concurrent is not None and max_concurrent < 1:
        raise RunFlagError("'--max-concurrent'", f"--max-concurrent must be at least 1, got {max_concurrent}")
    if (card is not None or story is not None) and max_concurrent is not None:
        raise RunFlagError("'--max-concurrent'", "--max-concurrent applies only to --milestone or --board")
