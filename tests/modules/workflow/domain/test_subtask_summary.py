import typing

from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary


def test_a_new_summary_is_a_clean_done():
    summary = SubtaskSummary()

    assert (summary.status, summary.results, summary.skipped, summary.warnings) == ("done", {}, [], [])
    assert (summary.failed_phase, summary.detail, summary.before_phase, summary.resumed_at) == (None, None, None, None)


def test_each_summary_has_its_own_lists():
    first = SubtaskSummary()
    first.warnings.append("phase 'review' gate 'coverage' warned: dipped")
    first.skipped.append("plan")
    first.results["spec"] = {"summary": "written"}

    second = SubtaskSummary()

    assert (second.results, second.skipped, second.warnings) == ({}, [], [])


def test_a_subtask_summary_may_report_stopped():
    assert typing.get_args(typing.get_type_hints(SubtaskSummary)["status"]) == ("done", "escalated", "stopped")


def test_summaries_compare_by_value():
    stopped = SubtaskSummary(status="stopped", before_phase="review", results={"spec": {}})

    assert stopped == SubtaskSummary(status="stopped", before_phase="review", results={"spec": {}})
    assert stopped != SubtaskSummary(status="stopped", before_phase="implement", results={"spec": {}})
