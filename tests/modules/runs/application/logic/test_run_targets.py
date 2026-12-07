from typing import Any

import pytest

from unlit.modules.runs.application.logic.run_targets import check_run_targets
from unlit.modules.runs.domain.errors import RunFlagError

CARD = "cbe34d00-9d8d-4f41-9c94-f99e665771b0"
NOTHING: dict[str, Any] = {
    "card": None, "milestone": None, "story": None, "board": False, "branch_prefix": None, "dry_run": False,
    "detach": False, "max_concurrent": None,
}
PREFIX_REQUIRED = ("'--branch-prefix'", "--branch-prefix is required with --card, --milestone or --story")
BLANK_BOARD_PREFIX = ("'--branch-prefix'", "--branch-prefix with --board needs a non-blank prefix, not a blank string")
DRY_RUN_DETACH = ("'--detach' / '--dry-run'", "--dry-run writes nothing and cannot be detached")
NO_TARGET = ("'--card' / '--milestone' / '--story' / '--board'", "one of --card, --milestone, --story or --board is required")
ONLY_MILESTONE_OR_BOARD = ("'--max-concurrent'", "--max-concurrent applies only to --milestone or --board")
BLANK_STORY = ("'--story'", "--story needs a card id or a title piece, not a blank string")


def checked(given: dict[str, Any]) -> None:
    return check_run_targets(**{**NOTHING, **given})


@pytest.mark.parametrize("given, refusal", [
    pytest.param({"board": True, "card": CARD, "branch_prefix": "m2"},
                 ("'--board' / '--card'", "give --board or --card, not both"), id="board-and-card"),
    pytest.param({"board": True, "milestone": "2", "branch_prefix": "m2"},
                 ("'--board' / '--milestone'", "give --board or --milestone, not both"), id="board-and-milestone"),
    pytest.param({"card": CARD, "milestone": "2", "branch_prefix": "m2"},
                 ("'--card' / '--milestone'", "give --card or --milestone, not both"), id="card-and-milestone"),
    pytest.param({"story": "S", "board": True, "branch_prefix": "m3"},
                 ("'--board' / '--story'", "give --board or --story, not both"), id="story-and-board"),
    pytest.param({"story": "S", "card": CARD, "branch_prefix": "m3"},
                 ("'--card' / '--story'", "give --card or --story, not both"), id="story-and-card"),
    pytest.param({"story": "S", "milestone": "M", "branch_prefix": "m3"},
                 ("'--milestone' / '--story'", "give --milestone or --story, not both"), id="story-and-milestone"),
    pytest.param({"card": CARD, "milestone": "2"},
                 ("'--card' / '--milestone'", "give --card or --milestone, not both"),
                 id="two-targets-before-a-missing-prefix"),
    pytest.param({"branch_prefix": "m2"}, NO_TARGET, id="no-target"),
    pytest.param({}, NO_TARGET, id="no-target-before-a-missing-prefix"),
    pytest.param({"milestone": "   ", "branch_prefix": "m2"},
                 ("'--milestone'", "--milestone needs a card id or a title substring, not a blank string"),
                 id="blank-milestone"),
    pytest.param({"story": "", "branch_prefix": "m3"}, BLANK_STORY, id="empty-story"),
    pytest.param({"story": "   ", "branch_prefix": "m3"}, BLANK_STORY, id="blank-story"),
    pytest.param({"milestone": "2"}, PREFIX_REQUIRED, id="no-prefix-milestone"),
    pytest.param({"card": CARD}, PREFIX_REQUIRED, id="no-prefix-card"),
    pytest.param({"story": "S"}, PREFIX_REQUIRED, id="no-prefix-story"),
    pytest.param({"board": True, "branch_prefix": ""}, BLANK_BOARD_PREFIX, id="empty-board-prefix"),
    pytest.param({"board": True, "branch_prefix": "   "}, BLANK_BOARD_PREFIX, id="blank-board-prefix"),
    pytest.param({"milestone": "M9", "branch_prefix": "m9", "dry_run": True, "detach": True}, DRY_RUN_DETACH,
                 id="detach-and-dry-run-milestone"),
    pytest.param({"card": CARD, "branch_prefix": "m9", "dry_run": True, "detach": True}, DRY_RUN_DETACH,
                 id="detach-and-dry-run-card"),
    pytest.param({"board": True, "dry_run": True, "detach": True}, DRY_RUN_DETACH, id="detach-and-dry-run-board"),
    pytest.param({"story": "S", "branch_prefix": "m3", "dry_run": True, "detach": True}, DRY_RUN_DETACH,
                 id="detach-and-dry-run-story"),
    pytest.param({"card": CARD, "branch_prefix": "m2", "dry_run": True},
                 ("'--dry-run'", "--dry-run previews a milestone and does not apply to --card"), id="dry-run-card"),
    pytest.param({"board": True, "max_concurrent": 0},
                 ("'--max-concurrent'", "--max-concurrent must be at least 1, got 0"), id="max-concurrent-zero-board"),
    pytest.param({"milestone": "M", "branch_prefix": "m", "max_concurrent": -1},
                 ("'--max-concurrent'", "--max-concurrent must be at least 1, got -1"),
                 id="max-concurrent-negative-milestone"),
    pytest.param({"card": CARD, "branch_prefix": "m2", "max_concurrent": 2}, ONLY_MILESTONE_OR_BOARD,
                 id="max-concurrent-with-card"),
    pytest.param({"story": "S", "branch_prefix": "m3", "max_concurrent": 1}, ONLY_MILESTONE_OR_BOARD,
                 id="max-concurrent-one-with-story"),
    pytest.param({"story": "S", "branch_prefix": "m3", "max_concurrent": 4}, ONLY_MILESTONE_OR_BOARD,
                 id="max-concurrent-four-with-story"),
    pytest.param({"story": "S", "branch_prefix": "m3", "max_concurrent": 0},
                 ("'--max-concurrent'", "--max-concurrent must be at least 1, got 0"),
                 id="max-concurrent-zero-with-story"),
])
def test_a_bad_combination_of_targets_is_refused(given, refusal):
    with pytest.raises(RunFlagError) as caught:
        checked(given)

    assert (caught.value.option, caught.value.message) == refusal


@pytest.mark.parametrize("given", [
    pytest.param({"board": True}, id="board"),
    pytest.param({"board": True, "branch_prefix": "sprint9", "max_concurrent": 2}, id="board-with-prefix-and-bound"),
    pytest.param({"board": True, "dry_run": True, "max_concurrent": 1}, id="board-dry-run"),
    pytest.param({"board": True, "detach": True}, id="board-detach"),
    pytest.param({"board": True, "detach": True, "branch_prefix": "p", "max_concurrent": 2}, id="board-detach-with-prefix"),
    pytest.param({"card": CARD, "branch_prefix": "m9", "detach": True}, id="card-detach"),
    pytest.param({"milestone": "M9", "branch_prefix": "m9", "detach": True, "max_concurrent": 2}, id="milestone-detach"),
    pytest.param({"milestone": "M9", "branch_prefix": "m9", "dry_run": True}, id="milestone-dry-run"),
    pytest.param({"story": "S", "branch_prefix": "m3"}, id="story"),
    pytest.param({"story": "S", "branch_prefix": "m3", "dry_run": True}, id="story-dry-run"),
    pytest.param({"story": "S", "branch_prefix": "m3", "detach": True}, id="story-detach"),
])
def test_an_accepted_combination_passes(given):
    assert checked(given) is None
