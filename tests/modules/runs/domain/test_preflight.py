from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from tests.modules.runs.builders import a_card_node, a_milestone_run
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.preflight import MilestonePreflight

RUN_ID = "20260924T120000Z-10000000"


def a_preflight() -> MilestonePreflight:
    return MilestonePreflight(
        root=Path("/repo"),
        resumed=None,
        milestone_card=a_card_node(1, "Milestone 3: orchestration"),
        plan=Census("Milestone 3: orchestration", []),
        levels=[],
        tips=[],
        keys=["card:m"],
        base_branch="main",
        branch_prefix="m3",
        max_concurrent=1,
        run_id=RUN_ID,
        run_record=a_milestone_run(RUN_ID),
    )


def test_a_preflight_is_frozen_and_equal_by_value():
    preflight = a_preflight()

    with pytest.raises(FrozenInstanceError):
        preflight.run_id = "other"  # type: ignore[misc]

    assert (preflight == a_preflight(), preflight.run_id) == (True, RUN_ID)
