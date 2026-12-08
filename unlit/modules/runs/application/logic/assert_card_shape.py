from unlit.modules.runs.application.logic.misplaced_cards import misplaced_cards
from unlit.modules.runs.application.logic.unchained_subtasks import unchained_subtasks
from unlit.modules.runs.domain.errors import CardShapeError
from unlit.modules.runs.domain.published import CardNode


def assert_card_shape(milestone: CardNode, only: str | None = None) -> None:
    """Refuse a milestone whose stories have a shape a run would plan wrongly.

    The stories are `milestone.children` in the order given; when `only` is not `None`, only the child whose id is
    `only` is judged, and an `only` that names no child judges nothing. Each judged story answers its depth-rule
    problems (`misplaced_cards`) and then its chain-rule problems (`unchained_subtasks`), story after story. When there
    is at least one, `CardShapeError` is raised with exactly
    `card shape: milestone "<title>" (<id>) has <n> problem(s) — <problem>; <problem> — a run drives the subtasks of a
    story, in the one order their blocked_by edges give; fix the board and run again`, on one line, the title and id
    as the milestone carries them and `<n>` the count of all problems. Returns `None` otherwise. The milestone's own
    status is not read.

    A cycle among the live subtasks of a judged story raises `CensusOrderError` unchanged, whatever problems were found
    before it. The milestone and the nodes under it are not changed.
    """
    problems: list[str] = []
    for story in milestone.children:
        if only is None or story.id == only:
            problems.extend(misplaced_cards(story))
            problems.extend(unchained_subtasks(story))
    if problems:
        joined = "; ".join(problems)
        raise CardShapeError(
            f'card shape: milestone "{milestone.title}" ({milestone.id}) has {len(problems)} problem(s) — {joined} — '
            "a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
        )
