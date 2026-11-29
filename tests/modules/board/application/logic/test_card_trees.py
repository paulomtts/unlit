from functools import reduce

import pytest

from tests.modules.board.builders import AWAY, C2_ID, F1_ID, GHOST, GONE, HOME, UNKNOWN, a_card, a_node
from unlit.modules.board.application.logic.card_trees import card_trees
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Blocker, Card, CardTree

DEPTH = 200


def _at(second: int) -> str:
    return f"2026-01-01T00:00:{second:02d}+00:00"


def _graph(cards: tuple[Card, ...], edges: tuple[tuple[str, str], ...] = (),
           others: tuple[tuple[str, Node], ...] = ()) -> dict[str, Node]:
    nodes = {card.id: a_node(card.status, card.parent_id, tuple(sorted(by for blocked, by in edges if blocked == card.id)),
                             title=card.title)
             for card in cards}
    return {**dict(others), **nodes}


def _t(card: Card, *children: CardTree, status: str = "todo", blockers: tuple[Blocker, ...] = ()) -> CardTree:
    return CardTree(card=card, status=status, blockers=blockers, children=children)


R1 = a_card(id="r1", title="R1", created_at=_at(1))
R2 = a_card(id="r2", title="R2", created_at=_at(2))
R3 = a_card(id="r3", title="R3", created_at=_at(3))
N = a_card(id="n", title="N", parent_id="r3", created_at=_at(4))
P = a_card(id="p", title="P", created_at=_at(1))
C = a_card(id="c", title="C", parent_id="p", created_at=_at(3))
K2 = a_card(id="k2", title="K2", parent_id="p", created_at=_at(2))
K1 = a_card(id="k1", title="K1", parent_id="p", created_at=_at(3))
G = a_card(id="g", title="G", parent_id="k1", created_at=_at(4))
GC = a_card(id="gc", title="GC", parent_id="c", created_at=_at(4))
B = a_card(id="b", title="B", created_at=_at(2))
B2 = a_card(id=C2_ID, title="B", created_at=_at(2))
CB = a_card(id="cb", title="CB", parent_id="p", created_at=_at(5))
M = a_card(id="m", title="M")
DONE = a_card(id="d", title="D", status="done")
LOOP_P = a_card(id="lp", title="LP", parent_id="lq", created_at=_at(1))
LOOP_Q = a_card(id="lq", title="LQ", parent_id="lp", created_at=_at(2))
FAR = a_node(owner=AWAY, title="Far")
BY_B = Blocker("b", "card", HOME, "B", "todo", False)
BY_B2 = Blocker(C2_ID, "card", HOME, "B", "todo", False)
BY_FAR = Blocker(F1_ID, "card", AWAY, "Far", "todo", False)
CHAIN = (a_card(id="n0", created_at="0"), *(a_card(id=f"n{i}", parent_id=f"n{i - 1}", created_at=str(i)) for i in range(1, DEPTH)))
CHAIN_TREE = reduce(lambda tree, card: _t(card, tree), reversed(CHAIN[:-1]), _t(CHAIN[-1]))


@pytest.mark.parametrize("root_id, cards, graph, then", [
    pytest.param(None, (), {}, (), id="an empty project (brd test_output.py:73)"),
    pytest.param(None, (R1, R2, R3, N), _graph((R1, R2, R3, N)), (_t(R1), _t(R2), _t(R3, _t(N))),
                 id="every root, oldest first, with its children (brd test_core.py:507)"),
    pytest.param(None, (P, C), _graph((P, C)), (_t(P, _t(C)),), id="a child is not a root"),
    pytest.param(None, (P, K2, K1, G), _graph((P, K2, K1, G)), (_t(P, _t(K2), _t(K1, _t(G))),),
                 id="children oldest first, at every depth"),
    pytest.param("p", (P, B, C), _graph((P, B, C), ((C.id, B.id),)), (_t(P, _t(C, status="blocked", blockers=(BY_B,))),),
                 id="a rooted tree (brd test_core.py:480)"),
    pytest.param("c", (P, C, GC), _graph((P, C, GC)), (_t(C, _t(GC)),), id="rooted at a child"),
    pytest.param(UNKNOWN, (P,), _graph((P,)), (), id="a root that is not among the cards"),
    pytest.param("p", (P, B2, C), _graph((P, B2, C), ((C.id, GHOST), (C.id, C2_ID))),
                 (_t(P, _t(C, status="blocked", blockers=(GONE, BY_B2))),),
                 id="nodes carry their blockers, a not-found one included, ascending (brd test_core.py:968)"),
    pytest.param(None, (M,), _graph((M,), ((M.id, F1_ID),), ((F1_ID, FAR),)), (_t(M, status="blocked", blockers=(BY_FAR,)),),
                 id="a foreign blocker on a node (brd test_cli.py:1077)"),
    pytest.param(None, (DONE,), _graph((DONE,)), (_t(DONE, status="done"),), id="a done card keeps its status"),
    pytest.param(None, (P, B, CB), _graph((P, B, CB), ((P.id, B.id),)),
                 (_t(P, _t(CB, status="blocked"), status="blocked", blockers=(BY_B,)), _t(B)),
                 id="a child of a blocked parent reads blocked"),
    pytest.param("lp", (LOOP_P, LOOP_Q), _graph((LOOP_P, LOOP_Q)), (_t(LOOP_P, _t(LOOP_Q)),),
                 id="a stored parent cycle, rooted, ends"),
    pytest.param(None, (R1, LOOP_P, LOOP_Q), _graph((R1, LOOP_P, LOOP_Q)), (_t(R1),),
                 id="a stored parent cycle is unreachable from the roots"),
])
def test_card_trees(root_id, cards, graph, then):
    assert card_trees(root_id, cards, graph) == then


def test_a_chain_200_cards_deep_answers_one_tree_that_deep():
    assert card_trees(None, CHAIN, _graph(CHAIN)) == (CHAIN_TREE,)
