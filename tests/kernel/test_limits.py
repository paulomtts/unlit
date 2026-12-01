import dataclasses
from datetime import UTC, datetime

import pytest

from unlit.kernel.limits import LimitHit


def test_a_limit_hit_is_plain_data():
    resets_at = datetime(2026, 10, 7, tzinfo=UTC)
    hit = LimitHit("other", resets_at, "raw")
    assert (hit.kind, hit.raw) == ("other", "raw")
    assert hit.resets_at == resets_at


def test_a_limit_hit_is_frozen_and_compares_by_value():
    hit = LimitHit("session", None, "raw")
    assert hit == LimitHit("session", None, "raw")
    assert hit.resets_at is None
    with pytest.raises(dataclasses.FrozenInstanceError):
        hit.raw = "other"
