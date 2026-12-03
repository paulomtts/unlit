import dataclasses

import pytest

from unlit.modules.workflow.domain.adoption import Adoption


def test_an_adoption_holds_a_turn_and_is_frozen():
    adoption = Adoption("explore", 1, "run-earlier", 2)

    assert adoption == Adoption(phase="explore", loop=1, source_run="run-earlier", floor=2)
    assert tuple(field.name for field in dataclasses.fields(Adoption)) == ("phase", "loop", "source_run", "floor")
    with pytest.raises(dataclasses.FrozenInstanceError):
        adoption.floor = 3  # type: ignore[misc]
