"""Графики этапа 5 по results/summary.csv."""
from __future__ import annotations

import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .common import LABELS, RESULTS

PANELS = [
    ("size_mb", "Размер на диске, МБ", False),
    ("load_s", "Время загрузки, с", False),
    ("q1_full_ms", "Полный проход (JOIN в НФБК), мс", False),
    ("q2a_adhoc_us", "Чтение по a, ad hoc, мкс", False),
    ("q3_update_b_ms", "Смена b у одного c, мс (лог. шкала)", True),
    ("q4_insert_us", "Одиночная вставка, мкс", False),
]
STYLE = {"t0": ("#c0392b", "o"), "n0": ("#7f8c8d", "s"), "n1": ("#2980b9", "^"),
         "n2": ("#8e44ad", "v"), "n3": ("#27ae60", "D")}


def main():
    rows = list(csv.DictReader(open(RESULTS / "summary.csv")))
    for n in sorted({int(r["n"]) for r in rows}):
        fig, axes = plt.subplots(2, 3, figsize=(14, 7.5))
        for ax, (m, title, log) in zip(axes.flat, PANELS):
            for v, (col, mk) in STYLE.items():
                pts = sorted((int(r["k"]), float(r[m])) for r in rows
                             if r["variant"] == v and int(r["n"]) == n and r[m] != "")
                ax.plot([p[0] for p in pts], [p[1] for p in pts], marker=mk, color=col,
                        label=LABELS[v])
            ax.set_xscale("log")
            if log:
                ax.set_yscale("log")
            ax.set_xticks([2, 10, 100]); ax.set_xticklabels(["2", "10", "100"])
            ax.set_xlabel("k — строк на одно значение C"); ax.set_title(title, fontsize=10)
            ax.grid(alpha=.3)
        axes[0, 0].legend(fontsize=8)
        fig.suptitle("R(A,B,C), AB→C, C→B: N = " + f"{n:,}".replace(",", " ") + " строк")
        fig.tight_layout()
        fig.savefig(RESULTS / f"fig_pg_n{n}.png", dpi=130)
        plt.close(fig)
        print("saved", f"fig_pg_n{n}.png")


if __name__ == "__main__":
    main()
