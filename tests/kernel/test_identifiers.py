from uuid import UUID

from unlit.kernel.identifiers import IdSource


class _One:
    def new(self) -> UUID:
        return UUID("3f2b8c1e-5d4a-4e6f-9a7b-0c1d2e3f4a5b")


class _None:
    def old(self) -> UUID:
        return UUID("3f2b8c1e-5d4a-4e6f-9a7b-0c1d2e3f4a5b")


def test_an_object_that_makes_ids_is_an_id_source():
    assert isinstance(_One(), IdSource)


def test_an_object_without_new_is_not_an_id_source():
    assert not isinstance(_None(), IdSource)
