"""Разбор структуры схемы из SQL DDL: таблицы, столбцы, PK, UNIQUE, FK.

Покрывает форматы, встречающиеся в Chinook, Sakila, Northwind (PostgreSQL) и
TPC-H (dss.ddl + dss.ri): ключи могут быть заданы внутри CREATE TABLE, через
ALTER TABLE ... ADD ..., а уникальные ключи — через CREATE UNIQUE INDEX."""
from __future__ import annotations

import re

_IDENT = r'[\w."]+'


def _strip_comments(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return re.sub(r"--[^\n]*", " ", sql)


def _name(raw: str) -> str:
    return raw.strip().strip('"').split(".")[-1].strip('"').lower()


def _cols(raw: str) -> list:
    return [_name(c) for c in raw.split(",") if c.strip()]


def _split_top(body: str) -> list:
    out, depth, cur = [], 0, []
    for ch in body:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        out.append("".join(cur))
    return out


def _body(sql: str, start: int) -> tuple:
    """Тело скобок, открывающихся в позиции start-1; возвращает (тело, конец)."""
    depth, i = 1, start
    while i < len(sql) and depth:
        depth += {"(": 1, ")": -1}.get(sql[i], 0)
        i += 1
    return sql[start:i - 1], i


def _add_constraint(tab: dict, kind: str, cols: list, ref=None) -> None:
    kind = kind.upper()
    if kind == "PRIMARY KEY":
        tab["pk"] = cols
    elif kind == "UNIQUE":
        if cols not in tab["unique"]:
            tab["unique"].append(cols)
    elif kind == "FOREIGN KEY" and ref:
        tab["fks"].append({"cols": cols, "ref_table": ref[0], "ref_cols": ref[1]})


def parse_ddl(sql: str) -> dict:
    sql = _strip_comments(sql)
    tables: dict = {}

    for m in re.finditer(rf"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?({_IDENT})\s*\(", sql, flags=re.I):
        name = _name(m.group(1))
        body, _ = _body(sql, m.end())
        tab = {"columns": [], "pk": [], "unique": [], "fks": []}
        for item in _split_top(body):
            item = " ".join(item.split())
            up = item.upper()
            c = re.match(r"(?:CONSTRAINT\s+\S+\s+)?(PRIMARY KEY|UNIQUE|FOREIGN KEY)\s*\(([^)]*)\)"
                         rf"(?:\s+REFERENCES\s+({_IDENT})\s*(?:\(([^)]*)\))?)?", item, flags=re.I)
            if c:
                ref = (_name(c.group(3)), _cols(c.group(4) or "")) if c.group(3) else None
                _add_constraint(tab, c.group(1), _cols(c.group(2)), ref)
                continue
            if up.startswith(("CONSTRAINT", "CHECK", "PRIMARY", "UNIQUE", "FOREIGN", "KEY", "INDEX")):
                continue
            col = _name(item.split()[0])
            tab["columns"].append(col)
            if "PRIMARY KEY" in up:
                tab["pk"] = [col]
            elif re.search(r"\bUNIQUE\b", up):
                tab["unique"].append([col])
            r = re.search(rf"REFERENCES\s+({_IDENT})\s*(?:\(([^)]*)\))?", item, flags=re.I)
            if r:
                tab["fks"].append({"cols": [col], "ref_table": _name(r.group(1)),
                                   "ref_cols": _cols(r.group(2) or "")})
        tables[name] = tab

    alter = re.compile(
        rf"ALTER\s+TABLE\s+(?:ONLY\s+)?({_IDENT})\s+ADD\s+(?:CONSTRAINT\s+\w+\s+)?"
        rf"(PRIMARY\s+KEY|UNIQUE|FOREIGN\s+KEY)\s*(?:\w+\s*)?\(([^)]*)\)"
        rf"(?:\s*REFERENCES\s+({_IDENT})\s*(?:\(([^)]*)\))?)?", flags=re.I | re.S)
    for m in alter.finditer(sql):
        t = _name(m.group(1))
        if t in tables:
            kind = " ".join(m.group(2).split())
            ref = (_name(m.group(4)), _cols(m.group(5) or "")) if m.group(4) else None
            _add_constraint(tables[t], kind, _cols(m.group(3)), ref)

    for m in re.finditer(rf"CREATE\s+UNIQUE\s+INDEX\s+\S+\s+ON\s+({_IDENT})\s*(?:USING\s+\w+\s*)?\(([^)]*)\)",
                         sql, flags=re.I):
        t = _name(m.group(1))
        cols = m.group(2)
        if t in tables and re.fullmatch(r"[\w\s,\"]+", cols):
            _add_constraint(tables[t], "UNIQUE", _cols(cols))

    # внешние ключи без списка столбцов ссылаются на PK родителя
    for tab in tables.values():
        for fk in tab["fks"]:
            if not fk["ref_cols"] and fk["ref_table"] in tables:
                fk["ref_cols"] = list(tables[fk["ref_table"]]["pk"])
    return tables
