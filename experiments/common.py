"""Общие утилиты: замеры времени, доверительные интервалы, запись CSV."""
from __future__ import annotations

import csv
import math
import time
from pathlib import Path

RESULTS = Path(__file__).parent / "results"
DATA = Path(__file__).parent / "data"


def timed(fn, *args, repeat: int = 1, **kwargs):
    """Возвращает (результат, лучшее время в секундах из repeat запусков)."""
    best = math.inf
    res = None
    for _ in range(repeat):
        t0 = time.perf_counter()
        res = fn(*args, **kwargs)
        best = min(best, time.perf_counter() - t0)
    return res, best


def wilson(k: int, n: int, z: float = 1.96):
    """Доверительный интервал Уилсона (95 %) для доли k/n."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def write_csv(path, rows: list) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    cols = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read_csv(path) -> list:
    with Path(path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
