"""Серия Б: сложность операций и пределы масштабирования.

Б1. Время основных операций от числа атрибутов n (случайные схемы, |F| = n).
Б2. Проверка сохранения ФЗ: Бири–Хониман против наивной (через проекции).
Б3. Схемы с 2^k ключами: число ключей и время поиска (проверка «полиномиальности
    относительно выхода» алгоритма Лукчези–Осборна)."""
from __future__ import annotations

import statistics

from fdtool import (FD, Schema, bcnf_decompose, bcnf_decompose_fast, candidate_keys, chase_lossless,
                    closure, minimal_cover, preserves_dependencies, preserves_naive,
                    project_fds, synthesize_3nf)
from fdtool.generate import random_schema

from .common import timed


def b1_operations(ns, seeds: int = 5, exact_limit: int = 14, proj_limit: int = 16, proj_min_limit: int = 11) -> list:
    rows = []
    for n in ns:
        acc: dict = {}
        sizes: list = []
        for sd in range(seeds):
            s = random_schema(n, n, seed=900 + 37 * n + sd)
            cover = minimal_cover(s.fds)

            def put(op, t):
                acc.setdefault(op, []).append(t)

            put("closure", timed(closure, sorted(s.attributes)[:2], s.fds, repeat=20)[1])
            put("minimal_cover", timed(minimal_cover, s.fds, repeat=3)[1])
            put("candidate_keys", timed(candidate_keys, s.attributes, cover, repeat=3)[1])
            bern, t = timed(synthesize_3nf, s)
            put("bernstein", t)
            put("chase", timed(chase_lossless, s.attributes, s.fds, bern.schemas)[1])
            put("bcnf_fast", timed(bcnf_decompose_fast, s)[1])
            if n <= exact_limit:
                put("bcnf_exact", timed(bcnf_decompose, s)[1])
            if n <= proj_limit:
                z = sorted(s.attributes)[: n - 1]
                raw, t = timed(project_fds, z, s.fds, max_attrs=proj_limit, minimize=False)
                put("projection_raw", t)
                sizes.append(len(raw))
                if n <= proj_min_limit:
                    put("projection_min", timed(project_fds, z, s.fds, max_attrs=proj_limit)[1])
        for op, ts in acc.items():
            rows.append({"n_attrs": n, "op": op, "median_s": statistics.median(ts), "max_s": max(ts),
                         "fds_out": statistics.median(sizes) if (op == "projection_raw" and sizes) else ""})
    return rows


def _split_decomposition(s: Schema):
    atoms = sorted(s.attributes)
    n = len(atoms)
    k = -(-2 * n // 3)               # две подсхемы по ⌈2n/3⌉ атрибутов с перекрытием
    return [frozenset(atoms[:k]), frozenset(atoms[n - k:])]


def b2_preservation(ns, seeds: int = 3) -> list:
    rows = []
    for n in ns:
        bh, nv = [], []
        agree = True
        for sd in range(seeds):
            s = random_schema(n, n, seed=500 + 41 * n + sd)
            dec = _split_decomposition(s)
            r1, t1 = timed(preserves_dependencies, s.fds, dec, repeat=3)
            r2, t2 = timed(preserves_naive, s.fds, dec, max_attrs=max(map(len, dec)))
            agree &= (r1 == r2)
            bh.append(t1)
            nv.append(t2)
        rows.append({"n_attrs": n, "sub_size": -(-2 * n // 3), "beeri_honeyman_s": statistics.median(bh),
                     "naive_s": statistics.median(nv), "agree": int(agree)})
    return rows


def pairs_schema(k: int) -> Schema:
    names = [f"a{i}" for i in range(k)] + [f"b{i}" for i in range(k)]
    u = frozenset(names)
    fds = []
    for i in range(k):
        fds += [FD(frozenset([f"a{i}"]), frozenset([f"b{i}"])), FD(frozenset([f"b{i}"]), frozenset([f"a{i}"]))]
    return Schema(u, tuple(fds), f"pairs{k}")


def b3_exponential_keys(ks) -> list:
    rows = []
    for k in ks:
        s = pairs_schema(k)
        keys, t = timed(candidate_keys, s.attributes, s.fds)
        rows.append({"pairs": k, "n_attrs": 2 * k, "n_keys": len(keys), "expected_2k": 2 ** k,
                     "time_s": t, "time_per_key_ms": 1000 * t / len(keys)})
    return rows
