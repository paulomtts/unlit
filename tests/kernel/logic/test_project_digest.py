import hashlib
import re
from pathlib import Path

from unlit.kernel.logic.project_digest import project_digest


def test_project_digest_matches_a_fixed_vector():
    assert project_digest(Path("/nonexistent/repo")) == "5b6e8e2d129e523b4fabf8a73dcdc18cb7f253565385fd9e6e5c0888ba865785"


def test_the_digest_is_64_lowercase_hex():
    digests = [project_digest(Path(text)) for text in ("/r/a", "/r/b", "/home/someone/Code/project")]
    assert ([bool(re.fullmatch("[0-9a-f]{64}", digest)) for digest in digests], len(set(digests))) == ([True, True, True], 3)


def test_the_digest_hashes_the_path_as_given():
    assert project_digest(Path("a/../b")) == hashlib.sha256(b"a/../b").hexdigest() == (
        "900ea8b7e0d8fe30857c1bb629272e28cfd7f7af61a81f7b6964b271b69dab69")
