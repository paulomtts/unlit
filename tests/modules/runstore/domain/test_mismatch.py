import dataclasses
from typing import get_args

import pytest

from unlit.modules.runstore.domain.mismatch import Mismatch, MismatchKind

_NODE: dict[str, str | int | None] = {"story": "s1", "card": None, "phase": None, "attempt": None}

_MISMATCH = Mismatch(node=_NODE, field="status", journal="done", projection="started", kind="stale")


def test_a_mismatch_has_its_five_fields_in_order():
    assert ([field.name for field in dataclasses.fields(Mismatch)], list(dataclasses.asdict(_MISMATCH).items())) == (
        ["node", "field", "journal", "projection", "kind"],
        [("node", _NODE), ("field", "status"), ("journal", "done"), ("projection", "started"), ("kind", "stale")],
    )


def test_a_mismatch_is_frozen_and_equal_by_fields():
    with pytest.raises(dataclasses.FrozenInstanceError):
        _MISMATCH.kind = "foreign"
    same = Mismatch(node=dict(_NODE), field="status", journal="done", projection="started", kind="stale")
    foreign = dataclasses.replace(_MISMATCH, kind="foreign")
    assert (same == _MISMATCH, foreign == _MISMATCH) == (True, False)


def test_a_mismatch_is_stale_or_foreign():
    assert set(get_args(MismatchKind)) == {"stale", "foreign"}
