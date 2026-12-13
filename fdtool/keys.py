"""Ключи-кандидаты (алгоритм Лукчези–Осборна) и классификация атрибутов."""
from __future__ import annotations

from collections import deque
from typing import Iterable

from .closure import closure
from .model import FD


def classify_attributes(universe: Iterable[str], fds: Iterable[FD]) -> dict:
    """left_only — только слева (входят в каждый ключ), right_only — только
    справа (не входят ни в один ключ), both — в обеих частях, none — не
    участвуют в ФЗ (входят в каждый ключ)."""
    universe = frozenset(universe)
    fds = list(fds)
    in_lhs = set().union(*[fd.lhs for fd in fds]) if fds else set()
    in_rhs = set().union(*[fd.rhs - fd.lhs for fd in fds]) if fds else set()
    return {
        "left_only": frozenset((universe & in_lhs) - in_rhs),
        "right_only": frozenset((universe & in_rhs) - in_lhs),
        "both": frozenset(universe & in_lhs & in_rhs),
        "none": frozenset(universe - in_lhs - in_rhs),
    }


def _reduce_to_key(s: Iterable[str], universe: frozenset, fds: list, core: frozenset) -> frozenset:
    key = set(s)
    for a in sorted(key - core):
        if universe <= closure(key - {a}, fds):
            key.discard(a)
    return frozenset(key)


def candidate_keys(universe: Iterable[str], fds: Iterable[FD]) -> list:
    """Все ключи-кандидаты. ФЗ должны быть заданы над universe
    (для подсхемы — после проекции). Алгоритм полиномиален по размеру входа
    и числу ключей (Lucchesi, Osborn, 1978)."""
    universe = frozenset(universe)
    fds = list(fds)
    cls = classify_attributes(universe, fds)
    core = cls["left_only"] | cls["none"]  # обязаны входить в любой ключ

    first = _reduce_to_key(universe - cls["right_only"], universe, fds, core)
    keys = [first]
    queue = deque([first])
    while queue:
        k = queue.popleft()
        for fd in fds:
            s = fd.lhs | (k - fd.rhs)
            if not any(key <= s for key in keys):
                new = _reduce_to_key(s, universe, fds, core)
                keys.append(new)
                queue.append(new)
    return sorted(keys, key=lambda k: (len(k), sorted(k)))


def prime_attributes(keys: Iterable[frozenset]) -> frozenset:
    out: set = set()
    for k in keys:
        out |= k
    return frozenset(out)
