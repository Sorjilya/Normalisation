from itertools import combinations

from fdtool import (check_2nf, check_3nf, check_bcnf, closure, equivalent,
                    highest_normal_form, minimal_cover, project_fds)
from fdtool.projection import ProjectionTooLarge

import pytest

from .conftest import ABC, S


def test_abc_is_3nf_not_bcnf():
    assert highest_normal_form(ABC.attributes, ABC.fds) == "3НФ"
    assert not check_3nf(ABC.attributes, ABC.fds)
    v = check_bcnf(ABC.attributes, ABC.fds)
    assert len(v) == 1 and str(v[0].fd) == "C → B"


def test_address_example():
    s = S(["street", "city", "zip"], "street city -> zip", "zip -> city")
    assert highest_normal_form(s.attributes, s.fds) == "3НФ"


def test_2nf_violation():
    # ключ AB; B -> C — частичная зависимость
    s = S("ABC", "AB -> C", "B -> C")  # C зависит от части ключа? ключ AB, B->C частичная
    assert check_2nf(s.attributes, s.fds)
    assert highest_normal_form(s.attributes, s.fds) == "1НФ"


def test_3nf_transitive_violation():
    s = S("ABC", "A -> B", "B -> C")
    assert not check_2nf(s.attributes, s.fds)
    assert check_3nf(s.attributes, s.fds)
    assert highest_normal_form(s.attributes, s.fds) == "2НФ"


def test_bcnf_schema():
    s = S("ABC", "A -> BC")
    assert highest_normal_form(s.attributes, s.fds) == "НФБК"


def test_hierarchy_bcnf_implies_3nf_implies_2nf(rnd):
    cover = minimal_cover(rnd.fds)
    u = rnd.attributes
    if not check_bcnf(u, cover):
        assert not check_3nf(u, cover)
    if not check_3nf(u, cover):
        assert not check_2nf(u, cover)


# ---------- проекция ----------
def test_projection_transitive():
    p = project_fds("AC", [__import__("fdtool").FD.parse("A -> B"), __import__("fdtool").FD.parse("B -> C")])
    assert [str(f) for f in p] == ["A → C"]


def test_projection_correct(rnd):
    atoms = sorted(rnd.attributes)
    z = frozenset(atoms[: max(2, len(atoms) - 1)])
    proj = project_fds(z, rnd.fds)
    assert all(fd.attributes <= z for fd in proj)
    for k in range(len(z) + 1):
        for c in combinations(sorted(z), k):
            assert closure(c, proj) == closure(c, rnd.fds) & z


def test_projection_guard():
    with pytest.raises(ProjectionTooLarge):
        project_fds([f"a{i}" for i in range(25)], [], max_attrs=10)
