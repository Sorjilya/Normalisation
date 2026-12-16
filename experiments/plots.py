"""Графики серий А, Б (matplotlib, бэкенд Agg)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .common import wilson  # noqa: E402

plt.rcParams.update({"figure.dpi": 130, "axes.grid": True, "grid.alpha": 0.3, "font.size": 10})


def _f(x):
    return float(x)


def _rate(rows, pred, num):
    sel = [r for r in rows if pred(r)]
    k = sum(1 for r in sel if num(r))
    lo, hi = wilson(k, len(sel))
    p = k / len(sel) if sel else float("nan")
    return p, lo, hi, len(sel)


def fig_a1(rows, out: Path, strategy="min_lhs"):
    nb = [r for r in rows if r["nf"] != "НФБК"]
    fig, ax = plt.subplots(figsize=(6.4, 4))
    for d in sorted({_f(r["density"]) for r in rows}):
        ns = sorted({int(r["n_attrs"]) for r in nb if _f(r["density"]) == d})
        pts = [_rate(nb, lambda r, n=n, d=d: int(r["n_attrs"]) == n and _f(r["density"]) == d,
                     lambda r: int(r[f"{strategy}_lost"]) > 0) for n in ns]
        ys = [p[0] for p in pts]
        err = [[p[0] - p[1] for p in pts], [p[2] - p[0] for p in pts]]
        ax.errorbar(ns, ys, yerr=err, marker="o", capsize=3, label=f"|F|/n ≈ {d}")
    ax.set_xlabel("число атрибутов n")
    ax.set_ylabel("доля схем с потерей ФЗ")
    ax.set_ylim(-0.02, 1.02)
    ax.set_title("Потеря зависимостей при декомпозиции до НФБК\n(схемы вне НФБК, 95 % интервал Уилсона)")
    ax.legend()
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def fig_a2(rows, out: Path, strategy="min_lhs"):
    nb = [r for r in rows if r["nf"] != "НФБК"]
    lost = lambda r: int(r[f"{strategy}_lost"]) > 0   # noqa: E731
    groups = [("ключи не\nперекрываются", lambda r: int(r["overlap_keys"]) == 0),
              ("ключи\nперекрываются", lambda r: int(r["overlap_keys"]) == 1)]
    for nf in ("1НФ", "2НФ", "3НФ"):
        groups.append((f"наивысшая\n{nf}", lambda r, nf=nf: r["nf"] == nf))
    fig, ax = plt.subplots(figsize=(7, 4))
    for i, (lab, pred) in enumerate(groups):
        p, lo, hi, n = _rate(nb, pred, lost)
        if n == 0:
            continue
        ax.bar(i, p, color="#4c72b0" if i < 2 else "#8172b2")
        ax.errorbar(i, p, yerr=[[p - lo], [hi - p]], color="k", capsize=3)
        ax.text(i, min(hi + 0.03, 1.0), f"n={n}", ha="center", fontsize=8)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([g[0] for g in groups], fontsize=8)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("доля схем с потерей ФЗ")
    ax.set_title("Потери ФЗ по классам схем (вне НФБК)")
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def fig_a3(rows, out: Path):
    nb = [r for r in rows if r["nf"] != "НФБК"]
    strategies = ["min_lhs", "max_gain", "random"]
    fig, ax = plt.subplots(figsize=(5.6, 3.8))
    for i, s in enumerate(strategies):
        p, lo, hi, n = _rate(nb, lambda r: True, lambda r, s=s: int(r[f"{s}_lost"]) > 0)
        ax.bar(i, p, color="#55a868")
        ax.errorbar(i, p, yerr=[[p - lo], [hi - p]], color="k", capsize=3)
    ax.set_xticks(range(len(strategies))); ax.set_xticklabels(strategies)
    ax.set_ylim(0, 1.05); ax.set_ylabel("доля схем с потерей ФЗ")
    ax.set_title("Стратегия выбора нарушающей ФЗ")
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def fig_a4(gt_by_n: dict, out: Path):
    ns = sorted(gt_by_n)
    keys = [("exists", "декомпозиция существует\n(полный перебор)"), ("min_lhs_found", "найдена min_lhs"),
            ("max_gain_found", "найдена max_gain"), ("random_found", "найдена random")]
    fig, ax = plt.subplots(figsize=(7, 4))
    w = 0.2
    for j, (k, lab) in enumerate(keys):
        ys = []
        for n in ns:
            nb = [r for r in gt_by_n[n] if r["nf"] != "НФБК"]
            ys.append(_rate(nb, lambda r: True, lambda r, k=k: int(r[k]))[0])
        ax.bar([i + j * w for i in range(len(ns))], ys, w, label=lab)
    ax.set_xticks([i + 1.5 * w for i in range(len(ns))]); ax.set_xticklabels([f"n = {n}" for n in ns])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("доля схем вне НФБК")
    ax.set_title("Существует ли декомпозиция «НФБК + без потерь + с сохранением ФЗ»")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def fig_b1(rows, out: Path):
    ops = []
    for r in rows:
        if r["op"] not in ops:
            ops.append(r["op"])
    fig, ax = plt.subplots(figsize=(7, 4.4))
    for op in ops:
        pts = sorted((int(r["n_attrs"]), max(_f(r["median_s"]), 1e-6)) for r in rows if r["op"] == op)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", ms=3, label=op)
    ax.set_yscale("log"); ax.set_xlabel("число атрибутов n"); ax.set_ylabel("время, с (медиана)")
    ax.set_title("Время операций от размера схемы (|F| = n)")
    ax.legend(fontsize=8, ncol=2)
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def fig_b2(rows, out: Path):
    fig, ax = plt.subplots(figsize=(6.2, 4))
    ns = [int(r["n_attrs"]) for r in rows]
    ax.plot(ns, [_f(r["beeri_honeyman_s"]) for r in rows], marker="o", label="Бири–Хониман")
    ax.plot(ns, [_f(r["naive_s"]) for r in rows], marker="s", label="через проекции (наивно)")
    ax.set_yscale("log"); ax.set_xlabel("число атрибутов n (две подсхемы по ⌈2n/3⌉)")
    ax.set_ylabel("время, с"); ax.set_title("Проверка сохранения зависимостей")
    ax.legend()
    fig.tight_layout(); fig.savefig(out); plt.close(fig)


def fig_b3(rows, out: Path):
    ks = [int(r["pairs"]) for r in rows]
    fig, ax = plt.subplots(figsize=(6.2, 4))
    ax.plot(ks, [int(r["n_keys"]) for r in rows], marker="o", label="число ключей (=2^k)")
    ax.plot(ks, [_f(r["time_s"]) * 1000 for r in rows], marker="s", label="время поиска, мс")
    ax.set_yscale("log"); ax.set_xlabel("число пар Aᵢ ↔ Bᵢ (k)")
    ax.set_title("Схемы с экспоненциальным числом ключей")
    ax.legend()
    fig.tight_layout(); fig.savefig(out); plt.close(fig)
