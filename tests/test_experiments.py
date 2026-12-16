"""Тесты кода экспериментов (на малых параметрах) и разбора DDL."""
import json
import math

import pytest

from experiments import series_a, series_b, series_c
from experiments.common import DATA, read_csv, timed, wilson, write_csv
from experiments.ddl import parse_ddl

DDL = """
-- комментарий
CREATE TABLE customers (
    id INT NOT NULL,
    name VARCHAR(20) NOT NULL,
    email VARCHAR(40) UNIQUE,
    CONSTRAINT customers_pk PRIMARY KEY (id)
);
CREATE TABLE orders (
    id INT PRIMARY KEY,
    customer_id INT REFERENCES customers (id),
    note TEXT,
    parent_id INT
);
CREATE TABLE order_lines (
    order_id INT NOT NULL,
    line_no INT NOT NULL,
    sku VARCHAR(10),
    price NUMERIC(10,2)
);
CREATE TABLE products (sku VARCHAR(10), title TEXT);
ALTER TABLE ONLY order_lines
    ADD CONSTRAINT ol_pk PRIMARY KEY (order_id, line_no);
ALTER TABLE order_lines ADD CONSTRAINT ol_fk FOREIGN KEY (order_id) REFERENCES orders;
ALTER TABLE orders ADD FOREIGN KEY orders_self (parent_id) REFERENCES orders;
ALTER TABLE products ADD PRIMARY KEY (sku);
ALTER TABLE order_lines ADD FOREIGN KEY (sku) REFERENCES products (sku);
CREATE UNIQUE INDEX uq_title ON products USING btree (title);
CREATE INDEX not_unique ON products (title);
"""


# ---------- common ----------
def test_wilson_and_timed(tmp_path):
    lo, hi = wilson(50, 100)
    assert 0.39 < lo < 0.5 < hi < 0.61
    assert wilson(0, 10)[0] == 0 and wilson(10, 10)[1] == 1
    assert math.isnan(wilson(0, 0)[0])
    res, t = timed(sum, [1, 2, 3], repeat=2)
    assert res == 6 and t >= 0
    write_csv(tmp_path / "x.csv", [{"a": 1, "b": "x"}, {"a": 2, "b": "y"}])
    assert read_csv(tmp_path / "x.csv") == [{"a": "1", "b": "x"}, {"a": "2", "b": "y"}]
    write_csv(tmp_path / "empty.csv", [])


# ---------- DDL ----------
def test_parse_ddl():
    t = parse_ddl(DDL)
    assert set(t) == {"customers", "orders", "order_lines", "products"}
    assert t["customers"]["pk"] == ["id"] and t["customers"]["unique"] == [["email"]]
    assert t["orders"]["pk"] == ["id"]
    assert t["orders"]["fks"][0] == {"cols": ["customer_id"], "ref_table": "customers", "ref_cols": ["id"]}
    assert t["order_lines"]["pk"] == ["order_id", "line_no"]
    # FK без списка столбцов -> PK родителя
    fk = [f for f in t["order_lines"]["fks"] if f["cols"] == ["order_id"]][0]
    assert fk["ref_table"] == "orders" and fk["ref_cols"] == ["id"]
    assert {"cols": ["parent_id"], "ref_table": "orders", "ref_cols": ["id"]} in t["orders"]["fks"]
    assert t["products"]["pk"] == ["sku"] and t["products"]["unique"] == [["title"]]


# ---------- серия В ----------
def test_unroll_and_reconstruct():
    db = parse_ddl(DDL)
    nodes = series_c.unroll(db, "order_lines", 3)
    labels = [n.label for n in nodes]
    assert labels[0] == "order_lines" and "order_lines>orders" in labels
    assert "order_lines>orders>orders" not in labels          # самоссылка пропущена
    row = series_c.run_universal("toy", db, "order_lines", 3)
    assert row["bern_exact"] == 1 and row["bern_lossless"] == 1 and row["bern_preserved"] == 1
    assert row["bcnf_lossless"] == 1 and row["bcnf_preserved"] == 1


def test_table_stats():
    s = series_c.table_stats(parse_ddl(DDL))
    assert s["tables"] == 4 and s["keyed_tables"] == 4 and s["composite_pk"] == 1
    assert s["multi_key_tables"] == 2 and s["overlapping_key_tables"] == 0


@pytest.mark.parametrize("name", ["northwind", "chinook", "tpch"])
def test_real_schemas_reconstruct(name):
    row = series_c.run_universal(name)
    assert row["bern_exact"] == 1 and row["bcnf_exact"] == 1
    assert row["bern_preserved"] == 1 and row["bcnf_preserved"] == 1 and row["bern_lossless"] == 1


def test_sakila_equivalent_keys_merge():
    row = series_c.run_universal("sakila")
    assert row["bern_exact"] == 0 and row["bern_lossless"] == 1 and row["bern_preserved"] == 1
    assert row["bern_schemas"] < row["expected_schemas"]       # store и staff слились


def test_sources_recorded():
    meta = json.loads((DATA / "SOURCES.json").read_text(encoding="utf-8"))
    assert set(meta) == {"chinook", "sakila", "northwind", "tpch"}


# ---------- серия А ----------
def test_series_a_small():
    rows = series_a.run_grid([4, 5], [0.5, 1.0], 6)
    assert len(rows) == 2 * 2 * 6
    assert all(int(r["bern_ok"]) == 1 for r in rows)             # теорема Бернштейна
    summ = series_a.summarize_losses(rows)
    assert summ["total"] == len(rows) and summ["bern_ok"] == len(rows)
    assert 0 <= summ["bcnf_share"] <= 1


def test_series_a_ground_truth_consistent():
    gt = series_a.ground_truth(3, 30)
    s = series_a.summarize_ground_truth(gt)
    assert s["found_but_not_exists"] == 0                         # эвристика не может опровергнуть перебор


def test_series_a_classic_schema():
    from tests.conftest import ABC
    row = series_a.analyze_one(ABC)
    assert row["nf"] == "3НФ" and row["overlap_keys"] == 1 and row["n_keys"] == 2
    assert row["min_lhs_preserved"] == 0 and row["bern_ok"] == 1


# ---------- серия Б ----------
def test_b3_exponential_keys():
    for r in series_b.b3_exponential_keys(range(1, 6)):
        assert r["n_keys"] == r["expected_2k"]


def test_b2_agree_and_b1_ops():
    rows = series_b.b2_preservation([6, 9], seeds=1)
    assert all(r["agree"] == 1 for r in rows)
    ops = {r["op"] for r in series_b.b1_operations([5], seeds=1)}
    assert {"closure", "candidate_keys", "bernstein", "bcnf_exact", "projection_raw", "projection_min"} <= ops


# ---------- графики и запуск ----------
def test_plots_and_runner(tmp_path):
    pytest.importorskip("matplotlib")
    from experiments import run_all
    run_all.main(["--quick", "--out", str(tmp_path)])
    assert (tmp_path / "summary_a_grid.json").exists()
    for f in ["fig_a1_loss_by_n.png", "fig_a2_loss_by_class.png", "fig_a3_strategies.png",
              "fig_a4_ground_truth.png", "fig_b1_time.png", "fig_b2_preservation.png", "fig_b3_keys.png"]:
        assert (tmp_path / f).stat().st_size > 1000
