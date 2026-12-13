"""Замыкание множества атрибутов и проверка выводимости ФЗ (аксиомы Армстронга)."""
from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from .model import FD


def closure(x: Iterable[str], fds: Iterable[FD]) -> frozenset:
    """Замыкание X⁺ относительно F. Алгоритм со счётчиками, время O(|F|·|U|)."""
    result = set(x)
    fds = list(fds)
    count = [len(fd.lhs) for fd in fds]
    where = defaultdict(list)
    for i, fd in enumerate(fds):
        for a in fd.lhs:
            where[a].append(i)

    stack = list(result)
    for i, fd in enumerate(fds):
        if count[i] == 0:  # пустая левая часть: следствие выводится сразу
            for b in fd.rhs:
                if b not in result:
                    result.add(b)
                    stack.append(b)
    while stack:
        a = stack.pop()
        for i in where.get(a, ()):
            count[i] -= 1
            if count[i] == 0:
                for b in fds[i].rhs:
                    if b not in result:
                        result.add(b)
                        stack.append(b)
    return frozenset(result)


def implies(fds: Iterable[FD], fd: FD) -> bool:
    """Проверка fd ∈ F⁺."""
    return fd.rhs <= closure(fd.lhs, fds)


def equivalent(f: Iterable[FD], g: Iterable[FD]) -> bool:
    """F⁺ = G⁺."""
    f, g = list(f), list(g)
    return all(implies(f, d) for d in g) and all(implies(g, d) for d in f)


def is_superkey(x: Iterable[str], universe: Iterable[str], fds: Iterable[FD]) -> bool:
    return frozenset(universe) <= closure(x, fds)
