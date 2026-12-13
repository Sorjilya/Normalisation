"""Минимальное (каноническое) покрытие множества ФЗ."""
from __future__ import annotations

from typing import Iterable

from .closure import closure
from .model import FD


def split_rhs(fds: Iterable[FD]) -> list:
    """Правые части из одного атрибута; тривиальные части отбрасываются."""
    out = []
    for fd in fds:
        for a in sorted(fd.rhs - fd.lhs):
            out.append(FD(fd.lhs, frozenset([a])))
    return out


def remove_extraneous_lhs(fds: list) -> list:
    """Удаляет лишние атрибуты из левых частей."""
    fds = list(fds)
    for i, fd in enumerate(fds):
        lhs = set(fd.lhs)
        for a in sorted(fd.lhs):
            if len(lhs) > 1 and fd.rhs <= closure(lhs - {a}, fds):
                lhs.discard(a)
        fds[i] = FD(frozenset(lhs), fd.rhs)
    return fds


def remove_redundant(fds: list) -> list:
    """Удаляет ФЗ, следующие из остальных."""
    fds = list(fds)
    i = 0
    while i < len(fds):
        rest = fds[:i] + fds[i + 1:]
        if fds[i].rhs <= closure(fds[i].lhs, rest):
            fds = rest
        else:
            i += 1
    return fds


def minimal_cover(fds: Iterable[FD]) -> list:
    """Минимальное покрытие: одноатрибутные правые части, без лишних атрибутов
    слева, без избыточных ФЗ. Результат детерминирован (отсортирован)."""
    step1 = split_rhs(sorted(fds, key=FD.sort_key))
    step1 = list(dict.fromkeys(step1))
    step2 = list(dict.fromkeys(remove_extraneous_lhs(step1)))
    step3 = remove_redundant(step2)
    return sorted(step3, key=FD.sort_key)


def group_by_lhs(fds: Iterable[FD]) -> list:
    """Объединяет ФЗ с одинаковой левой частью: X→A, X→B  =>  X→AB."""
    groups: dict = {}
    for fd in fds:
        groups.setdefault(fd.lhs, set()).update(fd.rhs)
    return sorted((FD(l, frozenset(r)) for l, r in groups.items()), key=FD.sort_key)
