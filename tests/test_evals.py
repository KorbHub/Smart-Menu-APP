"""Test the tests: a scorer that cannot fail is worth nothing."""

import copy
from collections import Counter

from evals.run import broken_gates, score, summary


def total(menus, k):
    n = Counter()
    for menu in menus:
        n += score(menu, "", "text", k)
    return summary(n)


def test_a_planted_fault_breaks_the_gate(k, menus):
    gates = {"all": {"wrongly cleared": {"max": 0}}}
    assert broken_gates({"all": total(menus, k)}, gates) == []

    faulty = copy.deepcopy(k)
    faulty.ingredients["dashi"]["contains"] = []
    faulty.ingredients["dashi"]["may"] = []
    assert broken_gates({"all": total(menus, faulty)}, gates) != []


def test_every_label_uses_known_tags(k, menus):
    for menu in menus:
        for name, label in menu["dishes"].items():
            assert set(label["contains"] + label["may"]) <= k.tags.keys(), name
            assert any(name in line for line in menu["lines"]), name
