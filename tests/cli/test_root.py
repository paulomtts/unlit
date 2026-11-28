def test_the_version_is_shown(client):
    assert "1.2.3" in client(version="1.2.3")(["--version"]).output
