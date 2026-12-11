PREFIX = "m3"
MILESTONE_TITLE = "Milestone 3: orchestration"


def shape_refusal(milestone: str, title: str, *problems: str) -> str:
    return (
        f'card shape: milestone "{title}" ({milestone}) has {len(problems)} problem(s) — '
        + "; ".join(problems)
        + " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )
