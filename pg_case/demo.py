"""Демонстрация: что принимает и что отвергает СУБД в каждом варианте (шаги 3–4 плана)."""
from __future__ import annotations

import json
import threading
import time

import psycopg

from .common import LABELS, RESULTS, build, connect


def try_exec(conn, sql, params=None):
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
        return "принято"
    except psycopg.Error as e:
        conn.rollback() if not conn.autocommit else None
        return f"отклонено [{e.sqlstate}]"


def audit(conn) -> int:
    """Число нарушений AB->C, найденных по склейке (для НФБК-вариантов)."""
    with conn.cursor() as cur:
        cur.execute("""SELECT count(*) FROM (SELECT x.a, y.b FROM s2 x JOIN s1 y USING (c)
                       GROUP BY x.a, y.b HAVING count(*) > 1) t""")
        return cur.fetchone()[0]


def sequential(variant: str) -> dict:
    conn = connect()
    build(conn, variant)
    out = {}
    with conn.cursor() as cur:
        if variant == "t0":
            out["1. вставка (a=1,b=10,c=1)"] = try_exec(conn, "INSERT INTO r3 VALUES (1,10,1)")
            out["2. нарушение AB->C: (a=1,b=10,c=2)"] = try_exec(conn, "INSERT INTO r3 VALUES (1,10,2)")
            out["3. нарушение C->B: (a=5,b=11,c=1)"] = try_exec(conn, "INSERT INTO r3 VALUES (5,11,1)")
            out["итог: нарушений в данных"] = "0"
        else:
            cur.execute("INSERT INTO s1 VALUES (1,10),(2,10)")
            out["1. вставка (a=1,c=1)"] = try_exec(conn, "INSERT INTO s2 VALUES (1,1)")
            out["2. нарушение AB->C: (a=1,c=2), b(c1)=b(c2)=10"] = try_exec(conn, "INSERT INTO s2 VALUES (1,2)")
            out["3. нарушение C->B: s1 (c=1,b=11)"] = try_exec(conn, "INSERT INTO s1 VALUES (1,11)")
            out["итог: нарушений в данных"] = str(audit(conn))
    conn.close()
    return out


def race(variant: str) -> dict:
    """Две параллельные транзакции вставляют (a=1,c=1) и (a=1,c=2); b одинаково."""
    setup = connect()
    build(setup, variant)
    with setup.cursor() as cur:
        cur.execute("INSERT INTO s1 VALUES (1,10),(2,10)")
    c1, c2 = connect(autocommit=False), connect(autocommit=False)
    for c in (c1, c2):
        with c.cursor() as cur:
            cur.execute("SET search_path = v_%s, public" % variant)
    res: dict = {}
    with c1.cursor() as cur:
        cur.execute("INSERT INTO s2 VALUES (1,1)")

    def second():
        try:
            with c2.cursor() as cur:
                cur.execute("INSERT INTO s2 VALUES (1,2)")
            c2.commit()
            res["t2"] = "принято"
        except psycopg.Error as e:
            c2.rollback()
            res["t2"] = f"отклонено [{e.sqlstate}]"

    t = threading.Thread(target=second)
    t.start()
    time.sleep(0.7)
    blocked = t.is_alive()
    c1.commit()
    t.join()
    out = {"вторая транзакция ждала первую": "да" if blocked else "нет",
           "вторая транзакция": res["t2"], "итог: нарушений в данных": str(audit(setup))}
    for c in (c1, c2, setup):
        c.close()
    return out


def main():
    out = {"sequential": {}, "race": {}}
    for v in ("t0", "n0", "n1", "n2", "n3"):
        out["sequential"][v] = sequential(v)
        print(f"== {LABELS[v]}")
        for k, val in out["sequential"][v].items():
            print(f"   {k}: {val}")
    for v in ("n1", "n2", "n3"):
        out["race"][v] = race(v)
        print(f"== гонка, {LABELS[v]}")
        for k, val in out["race"][v].items():
            print(f"   {k}: {val}")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "demo.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
