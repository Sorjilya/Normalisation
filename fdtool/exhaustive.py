"""Полный перебор декомпозиций для малых схем (эталон для теорем и экспериментов)."""
from __future__ import annotations

from itertools import combinations
from typing import Iterator

from .bcnf import is_bcnf_subschema
from .lossless import is_lossless
from .model import Schema
from .preserve import preserves_dependencies


def antichain_covers(universe: frozenset) -> Iterator[list]:
    """Все семейства попарно несравнимых подмножеств, покрывающих universe
    (декомпозиции без вложенных схем). Для |U| ≤ 5 перебор приемлем."""
    atoms = sorted(universe)
    subsets = [frozenset(c) for k in range(1, len(atoms) + 1) for c in combinations(atoms, k)]

    def rec(i: int, chosen: list):
        if i == len(subsets):
            if frozenset().union(*chosen) == universe:
                yield list(chosen)
            return
        yield from rec(i + 1, chosen)
        s = subsets[i]
        if all(not (s <= t or t <= s) for t in chosen):
            chosen.append(s)
            yield from rec(i + 1, chosen)
            chosen.pop()

    if universe:
        yield from rec(0, [])


def decomposition_exists(schema: Schema, *, bcnf: bool, lossless: bool = True,
                         preserving: bool = True, nontrivial_only: bool = False):
    """Есть ли декомпозиция с заданными свойствами? Возвращает её или None.
    nontrivial_only=True исключает тривиальную декомпозицию {U}."""
    for fam in antichain_covers(schema.attributes):
        if nontrivial_only and len(fam) == 1:
            continue
        if lossless and not is_lossless(schema.attributes, schema.fds, fam):
            continue
        if preserving and not preserves_dependencies(schema.fds, fam):
            continue
        if bcnf and not all(is_bcnf_subschema(r, schema.fds) for r in fam):
            continue
        return fam
    return None
