import asyncio
from pathlib import Path

import pytest
from pygents import ContextItem, ContextPool, ContextQueue

from unlit.modules.workflow.adapters.pool_codec import SKIPPED, SUBTASK, PoolCodec
from unlit.modules.workflow.domain.context_codec import ContextCodec


def test_binding_table_rebuilds_seed_results_and_feedback():
    async def scenario():
        pool, memory = ContextPool(), ContextQueue(limit=10)
        await pool.add(PoolCodec.seed_item({"branch": "m6/task-x-1234abcd", "worktree": Path("/w")}))
        await pool.add(
            ContextItem(
                id="spec",
                description="spec result",
                content=ContextCodec.encode({"path": Path("docs/s.md"), "note": None}),
            )
        )
        await memory.append(ContextItem(content={"for": "spec", "from": "validate_spec", "detail": "no error path"}))
        await memory.append(ContextItem(content={"for": "plan", "from": "validate_plan", "detail": "other"}))
        return PoolCodec.binding_table(pool, memory, "spec"), memory

    table, memory = asyncio.run(scenario())

    assert table["branch"] == "m6/task-x-1234abcd"
    assert table["worktree"] == Path("/w")
    assert table["spec"] == {"path": Path("docs/s.md"), "note": None}
    assert table["feedback"] == [{"for": "spec", "from": "validate_spec", "detail": "no error path"}]
    assert table["feedback"][0] is not memory.items[0].content


def test_binding_table_excludes_the_skipped_item():
    async def scenario():
        pool, memory = ContextPool(), ContextQueue(limit=10)
        await pool.add(PoolCodec.seed_item({"branch": "b"}))
        await pool.add(ContextItem(id=SKIPPED, description="skipped phases", content=["critic"]))
        return PoolCodec.binding_table(pool, memory, "plan")

    assert asyncio.run(scenario()) == {"branch": "b", "feedback": []}


def test_binding_table_ignores_non_mapping_queue_items():
    async def scenario():
        pool, memory = ContextPool(), ContextQueue(limit=10)
        await pool.add(PoolCodec.seed_item({"branch": "b"}))
        await memory.append(ContextItem(content="a free-text note"))
        await memory.append(ContextItem(content={"for": "plan", "from": "review", "detail": "d"}))
        return PoolCodec.binding_table(pool, memory, "plan")

    assert asyncio.run(scenario())["feedback"] == [{"for": "plan", "from": "review", "detail": "d"}]


def test_seed_item_is_the_reserved_subtask_item():
    item = PoolCodec.seed_item({"worktree": Path("/w")})

    assert item.id == SUBTASK == "subtask"
    assert SKIPPED == "skipped"
    assert item.description == "fixed subtask context"
    assert item.content == {"worktree": {"$path": "/w"}}


def test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed():
    async def scenario():
        pool, memory = ContextPool(), ContextQueue(limit=10)
        await pool.add(PoolCodec.seed_item({"worktree": Path("/w")}))
        await pool.add(ContextItem(id="worktree", description="worktree result", content=ContextCodec.encode(Path("/other"))))
        return PoolCodec.binding_table(pool, memory, "plan"), [item.id for item in pool.items]

    table, ids = asyncio.run(scenario())

    assert table["worktree"] == Path("/w")
    assert "worktree" in ids


def test_binding_table_without_a_seed_raises_key_error():
    with pytest.raises(KeyError):
        PoolCodec.binding_table(ContextPool(), ContextQueue(limit=10), "plan")
