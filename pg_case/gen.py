"""Генератор данных R(A,B,C), согласованных с AB->C и C->B.

n — число строк в R, k — коэффициент избыточности (в среднем строк на одно значение C).
b = c mod NB, поэтому C->B выполнена по построению; AB->C обеспечивается тем,
что для одного a все связанные c имеют разные b.
"""
from __future__ import annotations

import argparse
import json
import random

from .common import DATA

NB_MAX = 1000
KEY = 1 << 32


def generate(n: int, k: int, seed: int = 1, n_ops: int = 2000, n_upd: int = 200):
    rng = random.Random(seed)
    n_c = max(n // k, 2)
    nb = min(NB_MAX, n_c)
    n_a = max(n // 4, 10)
    used_ac: set[int] = set()
    used_ab: set[int] = set()
    rows: list[tuple[int, int]] = []
    while len(rows) < n:
        a, c = rng.randrange(n_a), rng.randrange(n_c)
        b = c % nb
        if a * KEY + c in used_ac or a * KEY + b in used_ab:
            continue
        used_ac.add(a * KEY + c)
        used_ab.add(a * KEY + b)
        rows.append((a, c))
    updates = rng.sample(range(n_c), min(n_upd, n_c))
    upd_set = set(updates)   # у этих c в ходе замеров меняется b: во вставках их не берём
    inserts: list[tuple[int, int]] = []
    while len(inserts) < n_ops:
        a, c = rng.randrange(n_a), rng.randrange(n_c)
        b = c % nb
        if c in upd_set or a * KEY + c in used_ac or a * KEY + b in used_ab:
            continue
        used_ac.add(a * KEY + c)
        used_ab.add(a * KEY + b)
        inserts.append((a, c))
    ops = {
        "n": n, "k": k, "n_c": n_c, "nb": nb, "n_a": n_a,
        "lookups": [rng.randrange(n_a) for _ in range(n_ops)],
        "inserts": inserts,
        "updates": updates,
    }
    return rows, ops


def write(n: int, k: int, seed: int = 1) -> None:
    rows, ops = generate(n, k, seed)
    d = DATA / f"n{n}_k{k}"
    d.mkdir(parents=True, exist_ok=True)
    nb, n_c = ops["nb"], ops["n_c"]
    with open(d / "ac.csv", "w") as f:
        f.writelines(f"{a},{c}\n" for a, c in rows)
    with open(d / "r3.csv", "w") as f:
        f.writelines(f"{a},{c % nb},{c}\n" for a, c in rows)
    with open(d / "cb.csv", "w") as f:
        f.writelines(f"{c},{c % nb}\n" for c in range(n_c))
    (d / "ops.json").write_text(json.dumps(ops))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, required=True)
    p.add_argument("--k", type=int, required=True)
    args = p.parse_args()
    write(args.n, args.k)
    print("ok", args.n, args.k)
