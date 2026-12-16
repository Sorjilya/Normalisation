"""Запуск экспериментов этапа 4 по частям.

    python -m experiments.run_all                    # все части, полный прогон
    python -m experiments.run_all --quick            # уменьшенный прогон (проверка)
    python -m experiments.run_all --only a_grid,figs # выбранные части

Части: a_grid (серия А1–А2), a_gt (А3, эталон перебором), b (серия Б),
c (серия В), figs (графики по сохранённым CSV). Каждая часть пишет свой CSV и
summary_<часть>.json, поэтому части можно запускать независимо и в любом порядке."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from . import series_a, series_b, series_c
from .common import RESULTS, read_csv, write_csv

PARTS = ("a_grid", "a_gt", "b", "c", "figs")
FULL = dict(ns=range(4, 13), densities=(0.3, 0.5, 0.8, 1.2), per_cell=120, gt={3: 300, 4: 300, 5: 200},
            b1_ns=range(4, 17), b1_seeds=5, b2_ns=range(6, 25, 3), b3_ks=range(1, 12))
QUICK = dict(ns=range(4, 7), densities=(0.5, 1.0), per_cell=8, gt={3: 20, 4: 10},
             b1_ns=range(4, 8), b1_seeds=1, b2_ns=(6, 9), b3_ks=range(1, 5))


def _save(out: Path, name: str, data: dict) -> None:
    (out / f"summary_{name}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str),
                                              encoding="utf-8")


def part_a_grid(cfg, out):
    t = time.perf_counter()
    rows = series_a.run_grid(cfg["ns"], cfg["densities"], cfg["per_cell"])
    write_csv(out / "a_grid.csv", rows)
    _save(out, "a_grid", {"losses": series_a.summarize_losses(rows), "seconds": time.perf_counter() - t})


def part_a_gt(cfg, out):
    t = time.perf_counter()
    summ = {}
    for n, cnt in cfg["gt"].items():
        gt = series_a.ground_truth(n, cnt)
        write_csv(out / f"a_ground_truth_n{n}.csv", gt)
        summ[n] = series_a.summarize_ground_truth(gt)
    _save(out, "a_gt", {"ground_truth": summ, "seconds": time.perf_counter() - t})


def part_b(cfg, out):
    t = time.perf_counter()
    write_csv(out / "b1_operations.csv", series_b.b1_operations(cfg["b1_ns"], seeds=cfg["b1_seeds"]))
    write_csv(out / "b2_preservation.csv", series_b.b2_preservation(cfg["b2_ns"]))
    write_csv(out / "b3_exponential_keys.csv", series_b.b3_exponential_keys(cfg["b3_ks"]))
    _save(out, "b", {"seconds": time.perf_counter() - t})


def part_c(cfg, out):
    t = time.perf_counter()
    stats, uni = series_c.run_all()
    write_csv(out / "c_table_stats.csv", stats)
    write_csv(out / "c_universal.csv", uni)
    _save(out, "c", {"table_stats": stats, "universal": uni, "seconds": time.perf_counter() - t})


def part_figs(cfg, out):
    from . import plots
    if (out / "a_grid.csv").exists():
        rows = read_csv(out / "a_grid.csv")
        plots.fig_a1(rows, out / "fig_a1_loss_by_n.png")
        plots.fig_a2(rows, out / "fig_a2_loss_by_class.png")
        plots.fig_a3(rows, out / "fig_a3_strategies.png")
    gt = {int(p.stem.split("_n")[-1]): read_csv(p) for p in sorted(out.glob("a_ground_truth_n*.csv"))}
    if gt:
        plots.fig_a4(gt, out / "fig_a4_ground_truth.png")
    if (out / "b1_operations.csv").exists():
        plots.fig_b1(read_csv(out / "b1_operations.csv"), out / "fig_b1_time.png")
        plots.fig_b2(read_csv(out / "b2_preservation.csv"), out / "fig_b2_preservation.png")
        plots.fig_b3(read_csv(out / "b3_exponential_keys.csv"), out / "fig_b3_keys.png")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--only", default=",".join(PARTS))
    ap.add_argument("--out", default=str(RESULTS))
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = QUICK if args.quick else FULL
    runners = {"a_grid": part_a_grid, "a_gt": part_a_gt, "b": part_b, "c": part_c, "figs": part_figs}
    for name in args.only.split(","):
        t = time.perf_counter()
        runners[name](cfg, out)
        print(f"{name}: готово за {time.perf_counter() - t:.0f} с", flush=True)


if __name__ == "__main__":
    main()
