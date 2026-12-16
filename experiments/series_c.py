"""Серия В: реальные учебные схемы (Chinook, Sakila, Northwind, TPC-H).

Из DDL известны только ключевые ФЗ (PK, UNIQUE), содержательные ФЗ вне ключей
в DDL не объявляются. Поэтому эксперимент строится так:

В1. Статистика по таблицам: сколько таблиц с несколькими ключами и с
    перекрывающимися ключами (то самое условие, при котором НФБК и сохранение
    ФЗ могут конфликтовать).
В2. «Обратная нормализация»: таблицы разворачиваются вдоль внешних ключей в одно
    универсальное отношение с ФЗ «ключ → все столбцы таблицы». Затем алгоритмы
    синтеза 3НФ и декомпозиции до НФБК запускаются на нём. Вопрос: восстанавливают
    ли они исходный дизайн, и теряются ли зависимости?"""
from __future__ import annotations

import json
from dataclasses import dataclass
from itertools import combinations

from fdtool import (FD, Schema, bcnf_decompose_fast, candidate_keys, chase_lossless,
                    highest_normal_form, lost_fds, minimal_cover, synthesize_3nf)
from fdtool.bcnf import is_bcnf_subschema
from fdtool.bernstein import remove_contained

from .common import DATA, timed

ROOTS = {  # (корневая таблица, глубина разворота)
    "northwind": ("order_details", 4),
    "chinook": ("invoice_line", 5),
    "sakila": ("rental", 5),
    "tpch": ("lineitem", 4),
}


def load_db(name: str) -> dict:
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def table_keys(tab: dict) -> list:
    keys = []
    for k in ([tab["pk"]] if tab["pk"] else []) + tab["unique"]:
        if k and k not in keys:
            keys.append(k)
    return keys


# ---------------- В1 ----------------
def table_stats(db: dict) -> dict:
    n_keyed = multi = overlap = composite_pk = 0
    for tab in db.values():
        keys = table_keys(tab)
        if not keys:
            continue
        n_keyed += 1
        cols = frozenset(tab["columns"])
        fds = [FD(frozenset(k), cols - frozenset(k)) for k in keys if cols - frozenset(k)]
        ck = candidate_keys(cols, fds)
        multi += len(ck) > 1
        overlap += any(a & b for a, b in combinations(ck, 2))
        composite_pk += len(tab["pk"]) > 1
    return {"tables": len(db), "keyed_tables": n_keyed, "no_key_tables": len(db) - n_keyed,
            "composite_pk": composite_pk, "multi_key_tables": multi, "overlapping_key_tables": overlap}


# ---------------- В2 ----------------
@dataclass
class Node:
    label: str
    table: str
    colmap: dict


def unroll(db: dict, root: str, max_depth: int) -> list:
    """Разворот таблиц вдоль внешних ключей. Столбец дочерней таблицы, на который
    ссылается FK, получает то же имя атрибута, что и FK-столбец родителя
    (равенство при соединении). Повторные вхождения таблицы (роли) различаются
    путём. Самоссылки и возврат к таблице-предку пропускаются."""
    nodes: list = []

    def expand(table, label, forced, ancestors, depth):
        tab = db[table]
        colmap = {c: forced.get(c, f"{label}.{c}") for c in tab["columns"]}
        nodes.append(Node(label, table, colmap))
        if depth >= max_depth:
            return
        seen = set()
        for fk in tab["fks"]:
            ref = fk["ref_table"]
            if ref == table or ref in ancestors or ref not in db or not fk["ref_cols"]:
                continue
            if any(c not in colmap for c in fk["cols"]):
                continue
            child = f"{label}>{ref}"
            if child in seen:
                child += "[" + ",".join(fk["cols"]) + "]"
            seen.add(child)
            forced_child = {rc: colmap[c] for c, rc in zip(fk["cols"], fk["ref_cols"])}
            expand(ref, child, forced_child, ancestors | {table}, depth + 1)

    expand(root, root, {}, frozenset(), 0)
    return nodes


def universal_schema(db: dict, nodes: list, name: str = "U") -> tuple:
    attrs, fds = set(), []
    for nd in nodes:
        node_attrs = frozenset(nd.colmap.values())
        attrs |= node_attrs
        for key in table_keys(db[nd.table]):
            if all(c in nd.colmap for c in key):
                lhs = frozenset(nd.colmap[c] for c in key)
                if node_attrs - lhs:
                    fds.append(FD(lhs, node_attrs - lhs))
    expected = remove_contained([frozenset(nd.colmap.values()) for nd in nodes])
    return Schema(frozenset(attrs), tuple(fds), name), expected


def _verify_bcnf(schemas, fds, limit=18):
    ok = 0
    skipped = 0
    for r in schemas:
        if len(r) > limit:
            skipped += 1
        elif is_bcnf_subschema(r, fds, limit):
            ok += 1
    return ok, skipped


def run_universal(db_name: str, db: dict | None = None, root: str | None = None, depth: int | None = None) -> dict:
    db = db or load_db(db_name)
    if root is None:
        root, depth = ROOTS[db_name]
    nodes = unroll(db, root, depth)
    schema, expected = universal_schema(db, nodes, f"U_{db_name}")
    cover = minimal_cover(schema.fds)
    keys, t_keys = timed(candidate_keys, schema.attributes, cover)
    row = {"db": db_name, "root": root, "depth": depth, "nodes": len(nodes),
           "distinct_tables": len({nd.table for nd in nodes}),
           "attrs": len(schema.attributes), "fds": len(schema.fds), "cover_fds": len(cover),
           "universal_keys": len(keys), "universal_nf": highest_normal_form(schema.attributes, cover),
           "expected_schemas": len(expected), "keys_time_s": t_keys}

    bern, t = timed(synthesize_3nf, schema)
    row.update({"bern_schemas": len(bern.schemas), "bern_exact": int(set(bern.schemas) == set(expected)),
                "bern_missing": len(set(expected) - set(bern.schemas)),
                "bern_extra": len(set(bern.schemas) - set(expected)),
                "bern_lossless": int(chase_lossless(schema.attributes, schema.fds, bern.schemas).lossless),
                "bern_preserved": int(not lost_fds(cover, bern.schemas)), "bern_time_s": t})

    fast, t = timed(bcnf_decompose_fast, schema)
    ok, skipped = _verify_bcnf(fast.schemas, schema.fds)
    row.update({"bcnf_schemas": len(fast.schemas), "bcnf_exact": int(set(fast.schemas) == set(expected)),
                "bcnf_missing": len(set(expected) - set(fast.schemas)),
                "bcnf_extra": len(set(fast.schemas) - set(expected)),
                "bcnf_lossless": int(chase_lossless(schema.attributes, schema.fds, fast.schemas).lossless),
                "bcnf_preserved": int(not lost_fds(cover, fast.schemas)),
                "bcnf_verified_ok": ok, "bcnf_verify_skipped": skipped, "bcnf_time_s": t})
    return row


def run_all(names=None) -> tuple:
    names = names or list(ROOTS)
    stats, uni = [], []
    for n in names:
        db = load_db(n)
        stats.append({"db": n, **table_stats(db)})
        uni.append(run_universal(n, db))
    return stats, uni
