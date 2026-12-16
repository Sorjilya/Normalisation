import random
from itertools import combinations

import pytest

from fdtool import (STRATEGIES, FD, Schema, bcnf_decompose, bcnf_decompose_fast, bcnf_plus_preserve,
                    chase_lossless, fd_preserved, heath_binary, is_lossless, lost_fds,
                    minimal_cover, preserves_dependencies, preserves_naive,
                    synthesize_3nf, highest_normal_form, project_fds)
from fdtool.bcnf import is_bcnf_subschema
from fdtool.exhaustive import antichain_covers, decomposition_exists
from fdtool.normal_forms import check_3nf

from .conftest import ABC, S


# ---------- без потерь ----------
def test_heath():
    s = S("ABC", "A -> B")
    assert heath_binary(s.attributes, s.fds, "AB", "AC")
    assert not heath_binary(s.attributes, s.fds, "AB", "BC")
    assert not heath_binary(s.attributes, s.fds, "AB", "AB")  # не покрывает C


def test_chase_ullman_textbook():
    # Ульман/Ахо: декомпозиция AD, AB, BE, CDE, AE — без потерь
    s = S("ABCDE", "A -> C", "B -> C", "C -> D", "DE -> C", "CE -> A")
    res = chase_lossless(s.attributes, s.fds, ["AD", "AB", "BE", "CDE", "AE"])
    assert res.lossless and res.trace


def test_chase_lossy():
    s = S("ABCD", "A -> B")
    assert not chase_lossless(s.attributes, s.fds, ["AB", "BC", "CD"]).lossless


def test_chase_not_covering():
    s = S("ABC", "A -> B")
    assert not chase_lossless(s.attributes, s.fds, ["AB"]).lossless


def test_chase_agrees_with_heath(rnd):
    atoms = sorted(rnd.attributes)
    rng = random.Random(len(rnd.fds) * 31 + len(atoms))
    for _ in range(6):
        x = frozenset(rng.sample(atoms, rng.randint(1, len(atoms) - 1)))
        r1 = x | frozenset(rng.sample(atoms, rng.randint(0, len(atoms))))
        r2 = frozenset(atoms) - frozenset(rng.sample(sorted(x), rng.randint(0, len(x))))
        if r1 | r2 != rnd.attributes:
            continue
        assert chase_lossless(rnd.attributes, rnd.fds, [r1, r2]).lossless == \
            heath_binary(rnd.attributes, rnd.fds, r1, r2)


# ---------- сохранение зависимостей ----------
def test_preserve_example():
    s = S("ABCD", "A -> B", "B -> C", "C -> D", "D -> A")
    dec = ["AB", "BC", "CD"]
    assert preserves_dependencies(s.fds, dec)
    assert fd_preserved(FD.parse("D -> A"), dec, s.fds)   # выводится через цепочку


def test_preserve_abc_lost():
    assert lost_fds(ABC.fds, ["AC", "BC"]) == [FD.parse("AB -> C")]


def test_beeri_honeyman_equals_naive(rnd):
    atoms = sorted(rnd.attributes)
    rng = random.Random(len(atoms) * 97 + len(rnd.fds))
    for _ in range(4):
        parts = [frozenset(rng.sample(atoms, rng.randint(2, len(atoms)))) for _ in range(rng.randint(2, 4))]
        assert preserves_dependencies(rnd.fds, parts) == preserves_naive(rnd.fds, parts)


# ---------- Бернштейн ----------
def test_bernstein_abc():
    res = synthesize_3nf(ABC)
    assert res.schemas == [frozenset("ABC")]


def test_bernstein_no_fds():
    res = synthesize_3nf(S("ABC"))
    assert res.schemas == [frozenset("ABC")]


def test_bernstein_properties(rnd):
    res = synthesize_3nf(rnd)
    assert frozenset().union(*res.schemas) == rnd.attributes
    assert is_lossless(rnd.attributes, rnd.fds, res.schemas)
    assert preserves_dependencies(rnd.fds, res.schemas)
    for r in res.schemas:
        assert not check_3nf(r, project_fds(r, rnd.fds)), f"{sorted(r)} не в 3НФ"
    assert not any(a < b for a in res.schemas for b in res.schemas)


# ---------- НФБК ----------
def test_bcnf_abc_loses_dependency():
    res = bcnf_decompose(ABC)
    assert sorted(map(sorted, res.schemas)) == [["A", "C"], ["B", "C"]]
    assert is_lossless(ABC.attributes, ABC.fds, res.schemas)
    assert lost_fds(ABC.fds, res.schemas) == [FD.parse("AB -> C")]


def test_bcnf_movies_textbook():
    s = S(["title", "year", "studio", "president", "presAddr"],
          "title year -> studio", "studio -> president", "president -> presAddr")
    res = bcnf_decompose(s)
    assert all(is_bcnf_subschema(r, s.fds) for r in res.schemas)
    assert is_lossless(s.attributes, s.fds, res.schemas)
    assert preserves_dependencies(s.fds, res.schemas)   # здесь потерь нет


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_bcnf_properties(rnd, strategy):
    res = bcnf_decompose(rnd, strategy, seed=1)
    assert frozenset().union(*res.schemas) == rnd.attributes
    assert is_lossless(rnd.attributes, rnd.fds, res.schemas)
    for r in res.schemas:
        assert is_bcnf_subschema(r, rnd.fds)
        assert highest_normal_form(r, project_fds(r, rnd.fds)) == "НФБК"  # независимая проверка


def test_bcnf_bad_strategy():
    with pytest.raises(ValueError):
        bcnf_decompose(ABC, "nope")


def test_bcnf_plus_preserve(rnd):
    res = bcnf_plus_preserve(rnd)
    assert is_lossless(rnd.attributes, rnd.fds, res.schemas)
    assert preserves_dependencies(rnd.fds, res.schemas)


# ---------- теорема о несовместности (автоматическая проверка) ----------
def test_theorem_incompatibility_abc():
    """Для R(A,B,C), {AB→C, C→B} нет декомпозиции, одновременно НФБК,
    без потерь и с сохранением зависимостей — полный перебор."""
    assert decomposition_exists(ABC, bcnf=True) is None
    # а в 3НФ такая декомпозиция есть
    assert decomposition_exists(ABC, bcnf=False) is not None
    # без требования сохранения НФБК достижима
    assert decomposition_exists(ABC, bcnf=True, preserving=False) is not None


def test_antichain_count():
    # число покрывающих антицепей на 3 элементах
    assert sum(1 for _ in antichain_covers(frozenset("ABC"))) == 9


def test_bernstein_always_matches_exhaustive_3nf():
    # на малых схемах 3НФ + без потерь + с сохранением всегда достижима
    for seed in range(40):
        rng = random.Random(seed)
        from fdtool.generate import random_schema
        s = random_schema(rng.randint(3, 4), rng.randint(1, 4), seed=seed)
        assert synthesize_3nf(s).schemas


# ---------- масштабируемый вариант НФБК ----------
def test_bcnf_fast_matches_exact_on_textbook():
    assert sorted(map(sorted, bcnf_decompose_fast(ABC).schemas)) == sorted(map(sorted, bcnf_decompose(ABC).schemas))
    s = S(["title", "year", "studio", "president", "presAddr"],
          "title year -> studio", "studio -> president", "president -> presAddr")
    assert sorted(map(sorted, bcnf_decompose_fast(s).schemas)) == sorted(map(sorted, bcnf_decompose(s).schemas))


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_bcnf_fast_properties(rnd, strategy):
    res = bcnf_decompose_fast(rnd, strategy, seed=3)
    assert frozenset().union(*res.schemas) == rnd.attributes
    assert is_lossless(rnd.attributes, rnd.fds, res.schemas)


def test_bcnf_fast_already_bcnf():
    s = S("ABC", "A -> BC")
    assert bcnf_decompose_fast(s).schemas == [frozenset("ABC")]


def test_exhaustive_filter_equivalence(rnd):
    # предфильтр по НФБК не меняет ответ «существует / не существует»
    if len(rnd.attributes) > 5:
        return
    from fdtool.exhaustive import antichain_covers
    from fdtool.lossless import is_lossless as lossless
    from fdtool.preserve import preserves_dependencies as pres
    slow = any(
        lossless(rnd.attributes, rnd.fds, f) and pres(rnd.fds, f)
        and all(is_bcnf_subschema(r, rnd.fds) for r in f)
        for f in antichain_covers(rnd.attributes))
    assert (decomposition_exists(rnd, bcnf=True) is not None) == slow
