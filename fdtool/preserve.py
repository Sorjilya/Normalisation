"""Проверка сохранения зависимостей."""
from __future__ import annotations

from typing import Iterable

from .closure import implies
from .model import FD
from .projection import project_fds


def fd_preserved(fd: FD, schemas: Iterable[Iterable[str]], fds: Iterable[FD]) -> bool:
    """Алгоритм Бири–Хонимана (1981): полиномиальная проверка без вычисления F⁺.
    Z := X; повторять Z := Z ∪ ((Z∩Rᵢ)⁺ ∩ Rᵢ) до стабилизации; ФЗ сохранена ⇔ Y ⊆ Z."""
    from .closure import closure
    fds = list(fds)
    schemas = [frozenset(s) for s in schemas]
    z = set(fd.lhs)
    changed = True
    while changed:
        changed = False
        for r in schemas:
            gain = closure(z & r, fds) & r
            if not gain <= z:
                z |= gain
                changed = True
    return fd.rhs <= z


def lost_fds(fds: Iterable[FD], schemas: Iterable[Iterable[str]]) -> list:
    """ФЗ из fds, не сохраняемые декомпозицией (метод Бири–Хонимана)."""
    fds = list(fds)
    schemas = [frozenset(s) for s in schemas]
    return [fd for fd in fds if not fd_preserved(fd, schemas, fds)]


def preserves_dependencies(fds, schemas) -> bool:
    return not lost_fds(fds, schemas)


def preserves_naive(fds: Iterable[FD], schemas: Iterable[Iterable[str]], max_attrs: int = 18) -> bool:
    """Определение «в лоб»: (F₁∪…∪Fₖ)⁺ ⊇ F, где Fᵢ — проекции. Экспоненциально;
    нужен как эталон для тестов и для сравнения времени в экспериментах."""
    fds = list(fds)
    union = []
    for r in schemas:
        union.extend(project_fds(r, fds, max_attrs=max_attrs, minimize=False))
    return all(implies(union, fd) for fd in fds)
