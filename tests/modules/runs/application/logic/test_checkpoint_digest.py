import pytest

from tests.modules.runs.builders import a_checkpoint
from unlit.modules.runs.application.logic.checkpoint_digest import refuse_changed_workflow
from unlit.modules.runs.domain.errors import CheckpointMismatchError


def test_a_checkpoint_under_the_current_digest_passes():
    assert refuse_changed_workflow(a_checkpoint("c1", 4, "parked", phase="plan"), "task", "task-digest") is None


def test_a_checkpoint_under_another_digest_is_refused_naming_seq_card_run_and_both_digests():
    checkpoint = a_checkpoint("c1", 4, "parked", phase="plan", digest="old-digest", run_id="20260924T120000Z-00000009")

    with pytest.raises(CheckpointMismatchError) as raised:
        refuse_changed_workflow(checkpoint, "task", "task-digest")

    assert str(raised.value) == (
        "workflow changed since checkpoint: checkpoint #4 of card c1 in run '20260924T120000Z-00000009' was saved under"
        " digest old-digest, but workflow 'task' now has digest task-digest; start new work with unlit run --milestone"
    )


def test_the_refusal_names_the_relaunch_given():
    checkpoint = a_checkpoint("c1", 4, "parked", phase="plan", digest="old-digest")

    with pytest.raises(CheckpointMismatchError, match="start new work with unlit run --story$"):
        refuse_changed_workflow(checkpoint, "task", "task-digest", "unlit run --story")
