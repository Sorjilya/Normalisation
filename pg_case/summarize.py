"""Сводка: медианы и IQR по раундам -> results/summary.csv и таблица в консоль."""
from __future__ import annotations

import csv
import statistics as st
from collections import defaultdict

from .common import LABELS, RESULTS

METRICS = ["q1_full_ms", "q2a_adhoc_us", "q2p_prepared_us", "q4_insert_us", "q3_update_b_ms", "q5_audit_ms"]


def iqr(xs):
    if len(xs) < 4:
        return 0.0
    q = st.quantiles(xs, n=4)
    return q[2] - q[0]


def summarize():
    load = {(r["variant"], int(r["n"]), int(r["k"])): r for r in csv.DictReader(open(RESULTS / "load.csv"))}
    g = defaultdict(list)
    for r in csv.DictReader(open(RESULTS / "rounds.csv")):
        g[(r["variant"], int(r["n"]), int(r["k"]))].append(r)
    out = []
    for key in sorted(g, key=lambda x: (x[1], x[2], list(LABELS).index(x[0]))):
        v, n, k = key
        row = {"variant": v, "n": n, "k": k, "rounds": len(g[key])}
        l = load.get(key, {})
        for f in ("load_s", "size_mb", "table_mb", "index_mb"):
            row[f] = l.get(f, "")
        for m in METRICS:
            xs = [float(r[m]) for r in g[key] if r[m] != ""]
            row[m] = round(st.median(xs), 3) if xs else ""
            row[m + "_iqr"] = round(iqr(xs), 3) if xs else ""
        out.append(row)
    fields = list(out[0])
    with open(RESULTS / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(out)
    return out


if __name__ == "__main__":
    for r in summarize():
        print(r["n"], r["k"], r["variant"], {m: r[m] for m in ["load_s", "size_mb"] + METRICS})
