from itertools import combinations

from fdtool import (FD, attrs, candidate_keys, classify_attributes, closure,
                    equivalent, implies, is_superkey, minimal_cover)
from fdtool.cover import group_by_lhs, remove_extraneous_lhs, split_rhs

from .conftest import ABC, S


def naive_closure(x, fds):
    res = set(x)
    changed = True
    while changed:
        changed = False
        for fd in fds:
            if fd.lhs <= res and not fd.rhs <= res:
                res |= fd.rhs
                changed = True
    return frozenset(res)


# ---------- замыкание ----------
def test_closure_textbook():
    fds = [FD.parse("A -> B"), FD.parse("B -> C")]
    assert closure("A", fds) == frozenset("ABC")
    assert closure("B", fds) == frozenset("BC")
    assert closure("C", fds) == frozenset("C")


def test_closure_empty_lhs():
    assert closure("A", [FD.parse(" -> B")]) == frozenset("AB")


def test_armstrong_derived_rules():
    fds = [FD.parse("A -> B"), FD.parse("A -> C")]
    assert implies(fds, FD.parse("A -> BC"))        # объединение
    assert implies(fds, FD.parse("AD -> BD"))       # дополнение
    assert implies([FD.parse("A -> B"), FD.parse("WB -> Z")], FD.parse("WA -> Z"))  # псевдотранзитивность
    assert implies([], FD.parse("AB -> A"))         # рефлексивность
    assert not implies(fds, FD.parse("B -> A"))


def test_closure_matches_naive(rnd):
    atoms = sorted(rnd.attributes)
    for k in range(0, len(atoms) + 1):
        for c in combinations(atoms, k):
            assert closure(c, rnd.fds) == naive_closure(c, rnd.fds)


def test_superkey():
    assert is_superkey("AB", "ABC", ABC.fds)
    assert is_superkey("AC", "ABC", ABC.fds)
    assert not is_superkey("A", "ABC", ABC.fds)


# ---------- минимальное покрытие ----------
def test_cover_textbook():
    # Ульман: A->BC, B->C, A->B, AB->C  =>  A->B, B->C
    fds = [FD.parse(s) for s in ["A -> BC", "B -> C", "A -> B", "AB -> C"]]
    assert minimal_cover(fds) == [FD.parse("A -> B"), FD.parse("B -> C")]


def test_cover_helpers():
    assert split_rhs([FD.parse("A -> AB")]) == [FD.parse("A -> B")]
    assert remove_extraneous_lhs([FD.parse("AB -> C"), FD.parse("A -> C")])[0] == FD.parse("A -> C")
    assert group_by_lhs([FD.parse("A -> B"), FD.parse("A -> C")]) == [FD.parse("A -> BC")]


def test_cover_properties(rnd):
    cover = minimal_cover(rnd.fds)
    assert equivalent(cover, rnd.fds)
    for i, fd in enumerate(cover):
        assert len(fd.rhs) == 1 and not fd.is_trivial()
        rest = cover[:i] + cover[i + 1:]
        assert not implies(rest, fd), f"избыточная {fd}"
        for a in fd.lhs:
            if len(fd.lhs) > 1:
                assert not implies(cover, FD(fd.lhs - {a}, fd.rhs)), f"лишний атрибут {a} в {fd}"


# ---------- ключи ----------
def brute_keys(universe, fds):
    atoms = sorted(universe)
    supers = [frozenset(c) for k in range(len(atoms) + 1) for c in combinations(atoms, k)
              if frozenset(universe) <= closure(c, fds)]
    return sorted((s for s in supers if not any(t < s for t in supers)), key=lambda k: (len(k), sorted(k)))


def test_keys_classic():
    assert candidate_keys("ABC", ABC.fds) == [frozenset("AB"), frozenset("AC")]
    assert candidate_keys("ABC", []) == [frozenset("ABC")]
    s = S("ABCD", "A -> B", "B -> C", "C -> D")
    assert candidate_keys(s.attributes, s.fds) == [frozenset("A")]


def test_keys_matches_bruteforce(rnd):
    assert candidate_keys(rnd.attributes, rnd.fds) == brute_keys(rnd.attributes, rnd.fds)


def test_classify():
    c = classify_attributes("ABCD", [FD.parse("A -> B"), FD.parse("B -> C")])
    assert c["left_only"] == {"A"} and c["right_only"] == {"C"}
    assert c["both"] == {"B"} and c["none"] == {"D"}


def test_exponential_number_of_keys():
    # n пар Ai <-> Bi даёт 2^n ключей
    n = 5
    u = {f"a{i}" for i in range(n)} | {f"b{i}" for i in range(n)}
    fds = []
    for i in range(n):
        fds += [FD.parse(f"a{i} -> b{i}", u), FD.parse(f"b{i} -> a{i}", u)]
    assert len(candidate_keys(u, fds)) == 2 ** n
