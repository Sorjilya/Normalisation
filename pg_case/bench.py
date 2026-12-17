"""Замеры стоимости вариантов (шаг 5 плана).

Методика (из-за шума общей машины сравнивать одиночные запуски нельзя):
  1) load    — каждый вариант грузится в свою схему b_<variant>; меряются время загрузки и размер;
  2) measure — чередующиеся раунды: в каждом раунде варианты обходятся в случайном порядке,
               каждый на своём соединении; в отчёт идут медианы по раундам и разброс (IQR).

python -m pg_case.bench load    --n 100000 --k 10 --variant n1
python -m pg_case.bench measure --n 100000 --k 10 --rounds 9
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import statistics
import time

from .common import DATA, RESULTS, VARIANTS, build, connect

LOAD_FIELDS = ["variant", "n", "k", "load_s", "load_s_all", "size_mb", "table_mb", "index_mb"]
ROUND_FIELDS = ["n", "k", "variant", "round", "q1_full_ms", "q2a_adhoc_us", "q2p_prepared_us",
                "q4_insert_us", "q3_update_b_ms", "q5_audit_ms"]
AUDIT = """SELECT count(*) FROM (SELECT x.a, y.b FROM s2 x JOIN s1 y USING (c)
           GROUP BY x.a, y.b HAVING count(*) > 1) t"""


def schema_of(variant: str) -> str:
    return f"b_{variant}"


def copy_file(conn, table_cols: str, path, batch: int | None = None):
    """COPY из файла; batch — число строк на транзакцию (None = одна транзакция)."""
    sql = f"COPY {table_cols} FROM STDIN WITH (FORMAT csv)"
    if batch is None:
        with conn.cursor() as cur, cur.copy(sql) as cp:
            with open(path, "rb") as f:
                while chunk := f.read(1 << 20):
                    cp.write(chunk)
        return
    with open(path, "rb") as f:
        while True:
            lines = [ln for _, ln in zip(range(batch), f)]
            if not lines:
                break
            with conn.cursor() as cur, cur.copy(sql) as cp:
                cp.write(b"".join(lines))


def sizes(conn, schema):
    with conn.cursor() as cur:
        cur.execute("""SELECT coalesce(sum(pg_table_size(c.oid)),0), coalesce(sum(pg_indexes_size(c.oid)),0)
                       FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                       WHERE n.nspname=%s AND c.relkind='r'""", (schema,))
        t, i = cur.fetchone()
    return float(t) / 2**20, float(i) / 2**20


def append_csv(path, fields, row):
    RESULTS.mkdir(exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fields)
        if new:
            w.writeheader()
        w.writerow(row)


RESULTS = RESULTS  # re-export


def load(n: int, k: int, variant: str, repeats: int = 1) -> dict:
    d = DATA / f"n{n}_k{k}"
    conn = connect()
    times = []
    for _ in range(repeats):
        build(conn, variant, schema=schema_of(variant))
        t0 = time.perf_counter()
        if variant == "t0":
            copy_file(conn, "r3 (a, b, c)", d / "r3.csv")
        else:
            copy_file(conn, "s1 (c, b)", d / "cb.csv")
            # advisory_xact_lock держится до конца транзакции: большая загрузка одним COPY
            # упирается в лимит блокировок, поэтому для n2 грузим пакетами
            copy_file(conn, "s2 (a, c)", d / "ac.csv", batch=2000 if variant == "n2" else None)
        times.append(time.perf_counter() - t0)
    with conn.cursor() as cur:
        cur.execute("ANALYZE")
    tb, ix = sizes(conn, schema_of(variant))
    conn.close()
    row = {"variant": variant, "n": n, "k": k, "load_s": round(statistics.median(times), 2),
           "load_s_all": "/".join(f"{t:.2f}" for t in times),
           "size_mb": round(tb + ix, 1), "table_mb": round(tb, 1), "index_mb": round(ix, 1)}
    return row


def measure(n: int, k: int, rounds: int, seed: int = 7) -> list[dict]:
    d = DATA / f"n{n}_k{k}"
    ops = json.loads((d / "ops.json").read_text())
    nb = ops["nb"]
    variants = list(VARIANTS)
    conns = {}
    for v in variants:
        c = connect()
        with c.cursor() as cur:
            cur.execute(f"SET search_path = {schema_of(v)}, public")
        conns[v] = c
    ni = len(ops["inserts"]) // rounds
    nu = len(ops["updates"]) // rounds
    lookups = ops["lookups"][:500]
    rng = random.Random(seed)
    rows = []
    for r in range(rounds):
        order = variants[:]
        rng.shuffle(order)
        for v in order:
            cur = conns[v].cursor()
            t0v = v == "t0"
            full = ("SELECT sum(b) FROM r3" if t0v else "SELECT sum(y.b) FROM s2 x JOIN s1 y USING (c)")
            point = ("SELECT b, c FROM r3 WHERE a = %s" if t0v
                     else "SELECT x.c, y.b FROM s2 x JOIN s1 y USING (c) WHERE x.a = %s")
            ins = ("INSERT INTO r3 (a, b, c) VALUES (%s, %s, %s)" if t0v
                   else "INSERT INTO s2 (a, c) VALUES (%s, %s)")
            upd = ("UPDATE r3 SET b = %s WHERE c = %s" if t0v else "UPDATE s1 SET b = %s WHERE c = %s")
            row = {"n": n, "k": k, "variant": v, "round": r}
            t = time.perf_counter(); cur.execute(full); cur.fetchall()
            row["q1_full_ms"] = (time.perf_counter() - t) * 1e3
            # Q2a: ad hoc (план строится при каждом выполнении, как у разовых запросов)
            cur.execute("SET plan_cache_mode = force_custom_plan")
            t = time.perf_counter()
            for a in lookups:
                cur.execute(point, (a,), prepare=False); cur.fetchall()
            row["q2a_adhoc_us"] = (time.perf_counter() - t) / len(lookups) * 1e6
            # Q2p: подготовленный запрос с универсальным планом (как у приложений с prepared statements)
            cur.execute("SET plan_cache_mode = force_generic_plan")
            for a in lookups[:50]:
                cur.execute(point, (a,), prepare=True); cur.fetchall()
            t = time.perf_counter()
            for a in lookups:
                cur.execute(point, (a,), prepare=True); cur.fetchall()
            row["q2p_prepared_us"] = (time.perf_counter() - t) / len(lookups) * 1e6
            cur.execute("SET plan_cache_mode = auto")   # дальше — настройки по умолчанию
            batch = ops["inserts"][r * ni:(r + 1) * ni]
            t = time.perf_counter()
            for a, c in batch:
                cur.execute(ins, (a, c % nb, c) if t0v else (a, c), prepare=True)
            row["q4_insert_us"] = (time.perf_counter() - t) / len(batch) * 1e6
            cs = ops["updates"][r * nu:(r + 1) * nu]
            t = time.perf_counter()
            for i, c in enumerate(cs):
                cur.execute(upd, (10_000_000 + r * nu + i, c), prepare=True)
            row["q3_update_b_ms"] = (time.perf_counter() - t) / len(cs) * 1e3
            if not t0v:
                t = time.perf_counter(); cur.execute(AUDIT); bad = cur.fetchone()[0]
                row["q5_audit_ms"] = (time.perf_counter() - t) * 1e3
                assert bad == 0, f"{v}: нарушения в корректных данных"
            else:
                row["q5_audit_ms"] = ""
            rows.append({kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in row.items()})
    for c in conns.values():
        c.close()
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["load", "measure"])
    p.add_argument("--n", type=int, required=True)
    p.add_argument("--k", type=int, required=True)
    p.add_argument("--variant", choices=list(VARIANTS))
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--rounds", type=int, default=10)
    a = p.parse_args()
    if a.cmd == "load":
        row = load(a.n, a.k, a.variant, a.repeats)
        print(row)
        append_csv(RESULTS / "load.csv", LOAD_FIELDS, row)
    else:
        for row in measure(a.n, a.k, a.rounds):
            append_csv(RESULTS / "rounds.csv", ROUND_FIELDS, row)
        print("rounds saved")


if __name__ == "__main__":
    main()
