"""Серия А: как часто НФБК-декомпозиция теряет зависимости на случайных схемах.

А1. Сетка (n атрибутов × плотность ФЗ): доля схем, где зависимости потеряны.
А2. Проверка гипотезы: потери сосредоточены на схемах с перекрывающимися ключами.
А3. Эталон: полным перебором (n ≤ 5) — сколько схем вообще допускают
    декомпозицию «НФБК + без потерь + с сохранением ФЗ» и сколько из них
    находят эвристики выбора нарушающей ФЗ."""
from __future__ import annotations

from itertools import combinations

from fdtool import (bcnf_decompose, candidate_keys, highest_normal_form, is_lossless,
                    lost_fds, minimal_cover, synthesize_3nf)
from fdtool.exhaustive import decomposition_exists
from fdtool.generate import random_schema

from .common import timed, wilson

STRATS = ("min_lhs", "max_gain", "random")


def make_schema(n: int, m: int, index: int, base_seed: int = 0):
    return random_schema(n, m, seed=base_seed + 100_000 * n + 1_000 * m + index)


def analyze_one(schema, strategies=STRATS, seed: int = 0) -> dict:
    cover = minimal_cover(schema.fds)
    keys = candidate_keys(schema.attributes, cover)
    overlap = any(a & b for a, b in combinations(keys, 2))
    nf = highest_normal_form(schema.attributes, cover)
    row = {"schema": schema.name, "n_attrs": len(schema.attributes), "n_fds": len(cover),
           "n_keys": len(keys), "overlap_keys": int(overlap), "nf": nf}

    bern, t = timed(synthesize_3nf, schema)
    row["bern_k"] = len(bern.schemas)
    row["bern_time"] = t
    # самопроверка теоремы Бернштейна на каждой схеме
    row["bern_ok"] = int(is_lossless(schema.attributes, schema.fds, bern.schemas)
                         and not lost_fds(cover, bern.schemas))

    for s in strategies:
        res, t = timed(bcnf_decompose, schema, s, seed=seed)
        lost = lost_fds(cover, res.schemas)
        row[f"{s}_k"] = len(res.schemas)
        row[f"{s}_lost"] = len(lost)
        row[f"{s}_preserved"] = int(not lost)
        row[f"{s}_time"] = t
    return row


def run_grid(ns, densities, n_per_cell: int, base_seed: int = 0, strategies=STRATS) -> list:
    rows = []
    for n in ns:
        for d in densities:
            m = max(2, round(d * n))
            for i in range(n_per_cell):
                schema = make_schema(n, m, i, base_seed)
                row = analyze_one(schema, strategies, seed=i)
                row["density"] = d
                row["m_fds_generated"] = m
                rows.append(row)
    return rows


def rate(rows, pred, num) -> dict:
    sel = [r for r in rows if pred(r)]
    k = sum(1 for r in sel if num(r))
    lo, hi = wilson(k, len(sel))
    return {"k": k, "n": len(sel), "rate": (k / len(sel)) if sel else float("nan"), "lo": lo, "hi": hi}


def summarize_losses(rows, strategy="min_lhs") -> dict:
    """Таблицы для А1/А2 по схемам, не находящимся в НФБК."""
    nb = [r for r in rows if r["nf"] != "НФБК"]
    lost = lambda r: int(r[f"{strategy}_lost"]) > 0   # noqa: E731
    out = {"total": len(rows), "non_bcnf": len(nb), "bcnf_share": 1 - len(nb) / len(rows) if rows else 0,
           "bern_ok": sum(int(r["bern_ok"]) for r in rows)}
    out["overall"] = rate(nb, lambda r: True, lost)
    out["by_n"] = {n: rate(nb, lambda r, n=n: r["n_attrs"] == n, lost)
                   for n in sorted({r["n_attrs"] for r in nb})}
    out["by_density"] = {d: rate(nb, lambda r, d=d: r["density"] == d, lost)
                         for d in sorted({r["density"] for r in nb})}
    out["by_overlap"] = {o: rate(nb, lambda r, o=o: int(r["overlap_keys"]) == o, lost) for o in (0, 1)}
    out["by_nf"] = {nf: rate(nb, lambda r, nf=nf: r["nf"] == nf, lost)
                    for nf in ("3НФ", "2НФ", "1НФ") if any(r["nf"] == nf for r in nb)}
    out["by_strategy"] = {s: rate(nb, lambda r: True, lambda r, s=s: int(r[f"{s}_lost"]) > 0)
                          for s in STRATS if f"{s}_lost" in nb[0]} if nb else {}
    # схемы, где стратегии расходятся по сохранению ФЗ
    if nb and all(f"{s}_preserved" in nb[0] for s in STRATS):
        diff = [r for r in nb if len({r[f"{s}_preserved"] for s in STRATS}) > 1]
        out["strategy_disagree"] = {"k": len(diff), "n": len(nb), "rate": len(diff) / len(nb)}
    # критерий Фишера: перекрытие ключей × потери
    try:
        from scipy.stats import fisher_exact
        a = sum(1 for r in nb if int(r["overlap_keys"]) and lost(r))
        b = sum(1 for r in nb if int(r["overlap_keys"]) and not lost(r))
        c = sum(1 for r in nb if not int(r["overlap_keys"]) and lost(r))
        d = sum(1 for r in nb if not int(r["overlap_keys"]) and not lost(r))
        odds, p = fisher_exact([[a, b], [c, d]])
        out["fisher"] = {"table": [[a, b], [c, d]], "odds_ratio": odds, "p": p}
    except ImportError:
        pass
    return out


# ---------------- А3: эталон полным перебором ----------------
def ground_truth(n: int, count: int, m: int | None = None, base_seed: int = 7) -> list:
    rows = []
    m = m or n
    for i in range(count):
        schema = make_schema(n, m, i, base_seed)
        cover = minimal_cover(schema.fds)
        nf = highest_normal_form(schema.attributes, cover)
        row = {"schema": schema.name, "n_attrs": n, "nf": nf}
        if nf == "НФБК":
            row["exists"] = 1
            for s in STRATS:
                row[f"{s}_found"] = 1
        else:
            row["exists"] = int(decomposition_exists(schema, bcnf=True) is not None)
            for s in STRATS:
                res = bcnf_decompose(schema, s, seed=i)
                row[f"{s}_found"] = int(not lost_fds(cover, res.schemas))
        rows.append(row)
    return rows


def summarize_ground_truth(rows) -> dict:
    nb = [r for r in rows if r["nf"] != "НФБК"]
    out = {"total": len(rows), "non_bcnf": len(nb)}
    out["exists"] = rate(nb, lambda r: True, lambda r: int(r["exists"]))
    for s in STRATS:
        out[f"{s}_found"] = rate(nb, lambda r: True, lambda r, s=s: int(r[f"{s}_found"]))
    # эвристика нашла, хотя не должна (проверка корректности перебора)
    out["found_but_not_exists"] = sum(1 for r in nb for s in STRATS if int(r[f"{s}_found"]) and not int(r["exists"]))
    out["exists_but_missed_min_lhs"] = sum(1 for r in nb if int(r["exists"]) and not int(r["min_lhs_found"]))
    return out
