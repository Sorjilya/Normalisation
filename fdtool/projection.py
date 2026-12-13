"""Проекция множества ФЗ на подсхему. Операция экспоненциальна по |Z|."""
from __future__ import annotations

from itertools import combinations
from typing import Iterable

from .closure import closure
from .cover import minimal_cover
from .model import FD


class ProjectionTooLarge(Exception):
    """Подсхема слишком велика для полного перебора подмножеств."""


def project_fds(z: Iterable[str], fds: Iterable[FD], max_attrs: int = 18, minimize: bool = True) -> list:
    """F[Z] = {X→Y ∈ F⁺ | X∪Y ⊆ Z}.

    Перебираются все X ⊆ Z; надмножества уже найденных суперключей Z
    пропускаются (их ФЗ следуют из ФЗ суперключа)."""
    z = frozenset(z)
    fds = list(fds)
    if len(z) > max_attrs:
        raise ProjectionTooLarge(f"|Z|={len(z)} > {max_attrs}")
    atoms = sorted(z)
    out = []
    superkeys: list = []
    for size in range(1, len(atoms)):
        for combo in combinations(atoms, size):
            x = frozenset(combo)
            if any(k <= x for k in superkeys):
                continue
            reach = closure(x, fds) & z
            if z <= reach:
                superkeys.append(x)
            gain = reach - x
            if gain:
                out.append(FD(x, gain))
    return minimal_cover(out) if minimize else out
