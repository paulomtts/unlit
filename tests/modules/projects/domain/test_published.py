from dataclasses import asdict

from unlit.modules.projects.domain.published import Project


def test_a_project_shows_its_fields_in_this_order():
    project = Project(id="i", name="n", root_path="/r", created_at="t")
    assert list(asdict(project).items()) == [("id", "i"), ("name", "n"), ("root_path", "/r"), ("created_at", "t")]
