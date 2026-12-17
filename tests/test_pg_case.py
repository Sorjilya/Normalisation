"""Тесты генератора данных этапа 5 (БД не нужна)."""
from fdtool import candidate_keys, lost_fds, is_lossless

from pg_case.gen import generate

from .conftest import ABC


def test_schema_matches_case_study():
    assert candidate_keys(ABC.attributes, ABC.fds) == [frozenset("AB"), frozenset("AC")]
    # НФБК-разбиение S1(C,B) + S2(A,C): без потерь, но AB->C теряется
    assert is_lossless(ABC.attributes, ABC.fds, ["BC", "AC"])
    lost = lost_fds(ABC.fds, ["BC", "AC"])
    assert len(lost) == 1 and set(lost[0].lhs) == set("AB") and set(lost[0].rhs) == set("C")


def test_generated_data_satisfies_fds():
    rows, ops = generate(2000, 10, seed=3, n_ops=100, n_upd=20)
    nb = ops["nb"]
    ab_to_c, c_to_b = {}, {}
    for a, c in rows + ops["inserts"]:
        b = c % nb
        assert ab_to_c.setdefault((a, b), c) == c        # AB -> C
        assert c_to_b.setdefault(c, b) == b              # C -> B
    assert len(set(rows)) == len(rows) == 2000           # ключ (A,C)


def test_inserts_do_not_touch_updated_c():
    rows, ops = generate(2000, 10, seed=3, n_ops=100, n_upd=20)
    upd = set(ops["updates"])
    assert all(c not in upd for _, c in ops["inserts"])
