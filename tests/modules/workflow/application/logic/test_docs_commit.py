import re
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from unlit.modules.workflow.application.logic.docs_commit import (
    BACKFILL_REFLOG,
    STALE_REF_PREFIX,
    SUBJECT_TEMPLATE,
    TRAILER_PREFIX,
    branch_carries,
    discarded_paths,
    excluded_range,
    is_stamped,
    linear_range,
    missing_document,
    not_a_worktree,
    plan_hash,
    rebuild_commit,
    required_base_branch,
    required_inside,
    required_relative_path,
    required_title,
    required_worktree,
    split_commit,
    stale_ref,
    with_trailer,
)
from unlit.modules.workflow.application.logic.gates import is_plan_hash

DIGEST = "a1b2c3d4"
HASH = "28140e8b"
P = "docs_commit.commit_documents"
ROOT = "/r/wt"
NOW = datetime(2026, 12, 3, 2, 7, 7, tzinfo=timezone.utc)
TIP = "7fc72f9f" + "a" * 32


def test_plan_hash_is_the_first_eight_hex_of_the_sha256():
    assert plan_hash(b"# plan\n\n<!-- task-pipeline: validated -->\n") == "9ac4d313"


def test_plan_hash_has_the_shape_the_reducer_accepts():
    digest = plan_hash(b"anything at all")

    assert digest == "25f4ec36"
    assert is_plan_hash(digest)


def test_plan_hash_changes_when_one_byte_of_the_plan_changes():
    assert (plan_hash(b"# plan\n\nbody\n"), plan_hash(b"# plan\n\nbody\n<!-- task-pipeline: validated -->\n")) == (
        "0e649680", "a26c1e12")
    assert (plan_hash(b"a"), plan_hash(b"b")) == ("ca978112", "3e23e816")


def test_plan_hash_of_bytes_that_are_not_utf8():
    assert plan_hash(b"\xff\xfe") == "b3d510ef"


def test_the_subject_and_the_trailer_are_frozen():
    assert SUBJECT_TEMPLATE.format(title="T") == "docs: add spec and plan for T"
    assert TRAILER_PREFIX == "Plan-Hash: "


@pytest.mark.parametrize("message, expected", [
    pytest.param("wip", "wip\n\nPlan-Hash: a1b2c3d4\n", id="subject-only"),
    pytest.param("subject\n\nbody line one\nbody line two\n",
                 "subject\n\nbody line one\nbody line two\n\nPlan-Hash: a1b2c3d4\n", id="subject-and-body"),
    pytest.param("subject\n\nbody\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n",
                 "subject\n\nbody\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nPlan-Hash: a1b2c3d4\n",
                 id="co-authored-block"),
    pytest.param("subject\n\nbody\n\n\n\n", "subject\n\nbody\n\nPlan-Hash: a1b2c3d4\n", id="extra-trailing-newlines"),
    pytest.param("subject\n\nNote this: the colon is mid-line prose\n",
                 "subject\n\nNote this: the colon is mid-line prose\n\nPlan-Hash: a1b2c3d4\n", id="prose-with-a-colon"),
    pytest.param("fix: the thing", "fix: the thing\n\nPlan-Hash: a1b2c3d4\n", id="subject-that-looks-like-a-trailer"),
    pytest.param("subject\n\nCo-Authored-By: X <x@y>\njust prose\n",
                 "subject\n\nCo-Authored-By: X <x@y>\njust prose\n\nPlan-Hash: a1b2c3d4\n",
                 id="a-last-paragraph-with-one-prose-line-is-not-a-trailer-block"),
    pytest.param("subject\n \t\nSigned-off-by: A <a@b>", "subject\n \t\nSigned-off-by: A <a@b>\nPlan-Hash: a1b2c3d4\n",
                 id="a-whitespace-only-line-splits-paragraphs"),
    pytest.param("", "\n\nPlan-Hash: a1b2c3d4\n", id="an-empty-message"),
])
def test_trailer_rule(message, expected):
    assert with_trailer(message, DIGEST) == expected


@pytest.mark.parametrize("check, message", [
    pytest.param(lambda: required_relative_path(None, "spec_path"), f"{P} needs a path string for spec_path, got None",
                 id="a none document"),
    pytest.param(lambda: required_relative_path("", "spec_path"), f"{P} needs a non-empty spec_path, got ''",
                 id="an empty document"),
    pytest.param(lambda: required_relative_path("   ", "plan_path"), f"{P} needs a non-empty plan_path, got '   '",
                 id="a blank document"),
    pytest.param(lambda: required_relative_path(7, "spec_path"), f"{P} needs a path string for spec_path, got 7",
                 id="an int document"),
    pytest.param(lambda: required_relative_path("/etc/passwd", "spec_path"),
                 f"{P} needs a worktree-relative spec_path, but '/etc/passwd' is absolute; `git add --` would stage a file "
                 "outside the run", id="an absolute document string"),
    pytest.param(lambda: required_relative_path(Path("/tmp/absolute-plan.md"), "plan_path"),
                 f"{P} needs a worktree-relative plan_path, but '/tmp/absolute-plan.md' is absolute; `git add --` would "
                 "stage a file outside the run", id="an absolute document path"),
    pytest.param(lambda: required_worktree(None), f"{P} needs an absolute worktree path, got None", id="a none worktree"),
    pytest.param(lambda: required_worktree("relative/worktree"),
                 f"{P} needs an existing absolute worktree directory, got 'relative/worktree'", id="a relative worktree"),
    pytest.param(lambda: required_worktree(""), f"{P} needs an existing absolute worktree directory, got ''",
                 id="an empty worktree"),
    pytest.param(lambda: required_worktree(5), f"{P} needs an absolute worktree path, got 5", id="an int worktree"),
    pytest.param(lambda: required_title(None),
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got None", id="a none card"),
    pytest.param(lambda: required_title(SimpleNamespace(title="  ")),
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got namespace(title='  ')",
                 id="a blank title"),
    pytest.param(lambda: required_title(SimpleNamespace()),
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got namespace()",
                 id="a card with no title"),
    pytest.param(lambda: required_title({"title": "x"}),
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got {{'title': 'x'}}",
                 id="a mapping with a title key"),
    pytest.param(lambda: required_title(SimpleNamespace(title=3)),
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got namespace(title=3)",
                 id="a title that is not a string"),
    pytest.param(lambda: required_base_branch(""), f"{P} needs a non-empty base_branch, got ''", id="an empty base"),
    pytest.param(lambda: required_base_branch("   "), f"{P} needs a non-empty base_branch, got '   '", id="a blank base"),
    pytest.param(lambda: required_base_branch(None), f"{P} needs a non-empty base_branch, got None", id="a none base"),
    pytest.param(lambda: discarded_paths({"discarded": "docs/a.md"}),
                 f"{P} needs a list of worktree-relative paths for discarded, got 'docs/a.md'", id="a discarded that is not a list"),
    pytest.param(lambda: discarded_paths({"discarded": ["docs/a.md", 7]}), f"{P} needs a path string for discarded, got 7",
                 id="a discarded item that is not a path"),
    pytest.param(lambda: discarded_paths({"discarded": ["/etc/passwd"]}, step="commit_spec"),
                 "docs_commit.commit_spec needs a worktree-relative discarded, but '/etc/passwd' is absolute; `git add --` would "
                 "stage a file outside the run", id="an absolute discarded item names the step"),
])
def test_a_bad_argument_is_refused(check, message):
    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        check()

    assert (type(raised.value), str(raised.value)) == (ValueError, message)


@pytest.mark.parametrize("check, kept", [
    pytest.param(lambda: required_relative_path("  docs/a.md \n", "spec_path"), "docs/a.md", id="a padded document is stripped"),
    pytest.param(lambda: required_relative_path(Path("docs/a.md"), "plan_path"), "docs/a.md", id="a document path is accepted"),
    pytest.param(lambda: required_worktree("  /abs/wt "), "/abs/wt", id="a padded worktree is stripped"),
    pytest.param(lambda: required_worktree(Path("/abs/wt")), "/abs/wt", id="a worktree path is accepted"),
    pytest.param(lambda: required_title(SimpleNamespace(title="  Spaced  ")), "  Spaced  ", id="a title keeps its padding"),
    pytest.param(lambda: required_base_branch(" main "), "main", id="a padded base is stripped"),
    pytest.param(lambda: discarded_paths(None), (), id="no plan_check answer"),
    pytest.param(lambda: discarded_paths("skipped"), (), id="a plan_check answer that is not a mapping"),
    pytest.param(lambda: discarded_paths({"found": True, "path": "p", "validated": True}), (), id="an answer with no discarded"),
    pytest.param(lambda: discarded_paths({"discarded": None}), (), id="a none discarded"),
    pytest.param(lambda: discarded_paths({"discarded": []}), (), id="an empty discarded"),
    pytest.param(lambda: discarded_paths({"discarded": [" docs/b.md ", Path("docs/a.md"), "docs/b.md"]}),
                 ("docs/b.md", "docs/a.md"), id="discarded paths stripped in order once each"),
    pytest.param(lambda: discarded_paths({"discarded": ("docs/a.md",)}), ("docs/a.md",), id="a discarded tuple"),
])
def test_a_good_argument_is_kept(check, kept):
    assert check() == kept


def test_not_a_worktree_names_the_value():
    error = not_a_worktree("/gone")

    assert (type(error), str(error)) == (ValueError, f"{P} needs an existing absolute worktree directory, got '/gone'")


@pytest.mark.parametrize("root, candidate, real_root, real_candidate, kept", [
    pytest.param(ROOT, Path("/r/wt/a.md"), Path(ROOT), Path("/r/wt/a.md"), Path("/r/wt/a.md"), id="a candidate under the root"),
    pytest.param(ROOT, Path(ROOT), Path(ROOT), Path(ROOT), Path(ROOT), id="the root itself"),
    pytest.param("/link/wt", Path("/link/wt/a.md"), Path("/real/wt"), Path("/real/wt/a.md"), Path("/real/wt/a.md"),
                 id="a root reached through a link keeps the real candidate"),
    pytest.param(ROOT, Path("/r/wt/../wt2/a.md"), Path(ROOT), Path("/r/wt2/a.md"),
                 f"{P} refuses spec_path '/r/wt/../wt2/a.md': it resolves to '/r/wt2/a.md', which is outside the worktree "
                 "'/r/wt'", id="a sibling sharing a prefix is refused"),
    pytest.param(ROOT, Path("/r/wt/.."), Path(ROOT), Path("/r"),
                 f"{P} refuses spec_path '/r/wt/..': it resolves to '/r', which is outside the worktree '/r/wt'",
                 id="a parent is refused"),
])
def test_containment(root, candidate, real_root, real_candidate, kept):
    if isinstance(kept, Path):
        assert required_inside(root, candidate, real_root, real_candidate, "spec_path") == kept
        return
    with pytest.raises(ValueError, match=re.escape(kept)) as raised:
        required_inside(root, candidate, real_root, real_candidate, "spec_path")
    assert str(raised.value) == kept


@pytest.mark.parametrize("field, message", [
    pytest.param("spec_path", f"{P} cannot find the spec_path document at '/r/wt/s.md'; the `spec` phase was supposed to "
                 "write it", id="the spec"),
    pytest.param("plan_path", f"{P} cannot find the plan_path document at '/r/wt/s.md'; the `plan` phase was supposed to "
                 "write it", id="the plan"),
])
def test_missing_document_names_the_phase(field, message):
    error = missing_document(field, Path("/r/wt/s.md"))

    assert (type(error), str(error)) == (ValueError, message)


@pytest.mark.parametrize("log, carries", [
    pytest.param(f"subject\n\nPlan-Hash: {HASH}\n", True, id="the exact line"),
    pytest.param(f"subject\n\n  Plan-Hash: {HASH}  \n", True, id="a padded line"),
    pytest.param(f"subject\n\nPlan-Hash: {HASH}0\n", False, id="the hash with a character after it"),
    pytest.param(f"subject\n\nx Plan-Hash: {HASH}\n", False, id="the trailer inside a longer line"),
    pytest.param("subject\n\nPlan-Hash: 0123abcd\n", False, id="another hash"),
    pytest.param("", False, id="an empty log"),
])
def test_whether_a_log_carries_the_trailer(log, carries):
    assert branch_carries(log, HASH) is carries


@pytest.mark.parametrize("message, stamped", [
    pytest.param(f"subject\n\nPlan-Hash: {DIGEST}\n", True, id="the current hash"),
    pytest.param("subject\n\nPlan-Hash: 0123abcd\n", True, id="another plan's hash"),
    pytest.param(f"subject\n\nPlan-Hash: {DIGEST}   \n", True, id="a hash with trailing spaces"),
    pytest.param("subject\n\nPlan-Hash: zzz\n", False, id="a malformed hash"),
    pytest.param("subject\n\nPlan-Hash: A1B2C3D4\n", False, id="an upper-case hash"),
    pytest.param(f"subject\n\nPlan-Hash: {DIGEST}e\n", False, id="a nine-character hash"),
    pytest.param(f"subject\n\n  Plan-Hash: {DIGEST}\n", False, id="an indented trailer"),
    pytest.param(f"subject\n\nPlan-Hash:{DIGEST}\n", False, id="no space after the colon"),
    pytest.param("", False, id="an empty message"),
])
def test_whether_a_message_is_stamped(message, stamped):
    assert is_stamped(message) is stamped


@pytest.mark.parametrize("raw, headers, message", [
    pytest.param("tree T\nparent P\n\nsubject\n", ["tree T", "parent P"], "subject\n", id="headers and message"),
    pytest.param("tree T\n\nsubject\n\nbody\n\n\nmore\n", ["tree T"], "subject\n\nbody\n\n\nmore\n",
                 id="a message holding blank lines is kept whole"),
    pytest.param("tree T\nparent P", ["tree T", "parent P"], "", id="a raw text with no blank line"),
    pytest.param("tree T\n\n", ["tree T"], "", id="an empty message"),
])
def test_a_raw_commit_splits_at_its_first_blank_line(raw, headers, message):
    assert split_commit(raw) == (headers, message)


@pytest.mark.parametrize("headers, message, rebuilt", [
    pytest.param(["tree T", "parent OLD", "author X <x@y> 981153306 +0530", "committer Y <y@z> 1015243567 -0700",
                  "encoding ISO-8859-1"], "m\n",
                 "tree T\nparent NEW\nauthor X <x@y> 981153306 +0530\ncommitter Y <y@z> 1015243567 -0700\n"
                 "encoding ISO-8859-1\n\nm\n",
                 id="the parent is replaced and every other header kept"),
    pytest.param(["tree T", "parent OLD", "author X", "committer Y", "gpgsig -----BEGIN PGP SIGNATURE-----", " ",
                  " iQEzBAABCAAdFiEE", " -----END PGP SIGNATURE-----", "encoding UTF-8"], "m\n",
                 "tree T\nparent NEW\nauthor X\ncommitter Y\nencoding UTF-8\n\nm\n",
                 id="a gpgsig header and its continuation lines are dropped"),
    pytest.param(["tree T", "parent OLD", "author X", "committer Y", "gpgsig-sha256 -----BEGIN SSH SIGNATURE-----",
                  " U1NIU0lH", " -----END SSH SIGNATURE-----"], "m\n",
                 "tree T\nparent NEW\nauthor X\ncommitter Y\n\nm\n", id="a gpgsig-sha256 header is dropped"),
    pytest.param(["tree T", "parent OLD", "author X", "committer Y", "mergetag object M", " type commit", " tag v1"], "m\n",
                 "tree T\nparent NEW\nauthor X\ncommitter Y\nmergetag object M\n type commit\n tag v1\n\nm\n",
                 id="a continuation of another header is kept"),
    pytest.param(["tree T", "author X", "committer Y"], "m\n", "tree T\nauthor X\ncommitter Y\n\nm\n",
                 id="a root commit gains no parent"),
    pytest.param(["tree T", "parent OLD"], "subject\n\n\nbody  \n\nPlan-Hash: 0123abcd",
                 "tree T\nparent NEW\n\nsubject\n\n\nbody  \n\nPlan-Hash: 0123abcd",
                 id="the message is carried byte for byte"),
])
def test_a_rebuilt_commit(headers, message, rebuilt):
    assert rebuild_commit(headers, "NEW", message) == rebuilt


@pytest.mark.parametrize("listing, rows", [
    pytest.param("", [], id="an empty listing"),
    pytest.param("a1 b1\na2 b2\n", [("a1", "b1"), ("a2", "b2")], id="two rows in order"),
    pytest.param("\na1 b1\n  \na2 b2\n", [("a1", "b1"), ("a2", "b2")], id="blank lines are skipped"),
    pytest.param("a1 b1\nm p1 p2\n", None, id="a row with three tokens"),
    pytest.param("a1 b1\nr\n", None, id="a row with one token"),
])
def test_a_linear_range(listing, rows):
    assert linear_range(listing) == rows


def test_the_excluded_range():
    assert (excluded_range("main", False), excluded_range("main", True)) == (["^main"], ["^main", "^origin/main"])


def test_the_stale_ref_names_the_branch_the_tip_and_the_time():
    assert STALE_REF_PREFIX == "refs/unlit/stale/"
    assert stale_ref("refs/heads/task-1", TIP, NOW) == "refs/unlit/stale/task-1/7fc72f9f-20261203T020707Z"
    assert stale_ref("refs/heads/feat/x", TIP, NOW) == "refs/unlit/stale/feat/x/7fc72f9f-20261203T020707Z"


def test_the_backfill_reflog_message():
    assert BACKFILL_REFLOG.format(digest="28140e8b") == "docs_commit: backfill Plan-Hash 28140e8b"
