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


def closure_steps(x: Iterable[str], fds: Iterable[FD]) -> list:
    """Замыкание X⁺ по шагам для показа решения: список (ФЗ, добавленные атрибуты).

    Каждый шаг — применение одной ФЗ, левая часть которой уже лежит в текущем
    результате и которая добавляет новые атрибуты. Итог совпадает с closure()."""
    result = set(x)
    fds = list(fds)
    steps: list = []
    changed = True
    while changed:
        changed = False
        for fd in fds:
            new = fd.rhs - result
            if fd.lhs <= result and new:
                result |= new
                steps.append((fd, frozenset(new)))
                changed = True
    return steps
