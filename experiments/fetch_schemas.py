"""Скачивает DDL открытых учебных баз и сохраняет разобранную структуру в data/*.json.

    python -m experiments.fetch_schemas

Сам SQL в репозиторий не кладётся (только извлечённые факты о структуре);
источники и контрольные суммы записываются в data/SOURCES.json."""
from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import date

from .common import DATA
from .ddl import parse_ddl

SOURCES = {
    "chinook": ["https://raw.githubusercontent.com/lerocha/chinook-database/master/ChinookDatabase/DataSources/Chinook_PostgreSql.sql"],
    "sakila": ["https://raw.githubusercontent.com/jOOQ/sakila/main/postgres-sakila-db/postgres-sakila-schema.sql"],
    "northwind": ["https://raw.githubusercontent.com/pthom/northwind_psql/master/northwind.sql"],
    "tpch": ["https://raw.githubusercontent.com/electrum/tpch-dbgen/master/dss.ddl",
             "https://raw.githubusercontent.com/electrum/tpch-dbgen/master/dss.ri"],
}


def fetch(url: str) -> str:
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    meta = {}
    for name, urls in SOURCES.items():
        texts = [fetch(u) for u in urls]
        tables = parse_ddl("\n".join(texts))
        (DATA / f"{name}.json").write_text(json.dumps(tables, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        meta[name] = {"urls": urls, "retrieved": date.today().isoformat(),
                      "sha256": [hashlib.sha256(t.encode()).hexdigest() for t in texts],
                      "tables": len(tables)}
        print(f"{name}: {len(tables)} таблиц")
    (DATA / "SOURCES.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
