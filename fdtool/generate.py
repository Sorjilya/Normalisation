"""Генератор случайных схем (понадобится для экспериментов этапа 4)."""
from __future__ import annotations

import random
from typing import Optional

from .model import FD, Schema


def random_schema(n_attrs: int, n_fds: int, max_lhs: int = 3, max_rhs: int = 2,
                  seed: Optional[int] = None) -> Schema:
    rng = random.Random(seed)
    names = [chr(ord("A") + i) if n_attrs <= 26 else f"A{i}" for i in range(n_attrs)]
    fds = []
    for _ in range(n_fds):
        lhs = rng.sample(names, rng.randint(1, min(max_lhs, n_attrs - 1)))
        rest = [a for a in names if a not in lhs]
        rhs = rng.sample(rest, rng.randint(1, min(max_rhs, len(rest))))
        fds.append(FD(frozenset(lhs), frozenset(rhs)))
    return Schema(frozenset(names), tuple(fds), f"R{seed if seed is not None else ''}")
