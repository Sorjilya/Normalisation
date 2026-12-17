"""Общее для этапа 5: подключение, сборка схем вариантов."""
from __future__ import annotations

import os
from pathlib import Path

HERE = Path(__file__).parent
SQL = HERE / "sql"
DATA = HERE / "data"
RESULTS = HERE / "results"
DSN = os.environ.get("PG_DSN", "postgresql://bench:bench@localhost/fdbench")

# вариант -> список SQL-файлов
VARIANTS = {
    "t0": ["r3.sql"],                     # 3НФ, одна таблица, все ФЗ защищены ограничениями
    "n0": ["bcnf.sql"],                   # НФБК без защиты AB->C
    "n1": ["bcnf.sql", "trig.sql"],       # НФБК + триггеры
    "n2": ["bcnf.sql", "trig_lock.sql"],  # НФБК + триггеры + advisory lock
    "n3": ["bcnf.sql", "s_ab.sql"],        # НФБК + вспомогательная таблица S_AB
}
LABELS = {
    "t0": "3НФ: одна таблица",
    "n0": "НФБК без защиты",
    "n1": "НФБК + триггер",
    "n2": "НФБК + триггер + lock",
    "n3": "НФБК + таблица S_AB",
}


def connect(autocommit: bool = True):
    import psycopg
    conn = psycopg.connect(DSN, autocommit=autocommit)
    with conn.cursor() as cur:
        cur.execute("SET synchronous_commit = off")
        cur.execute("SET jit = off")
        cur.execute("SET max_parallel_workers_per_gather = 0")
    return conn


def build(conn, variant: str, schema: str | None = None) -> str:
    """Пересоздаёт схему варианта и делает её текущей (search_path)."""
    schema = schema or f"v_{variant}"
    with conn.cursor() as cur:
        cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        cur.execute(f"CREATE SCHEMA {schema}")
        cur.execute(f"SET search_path = {schema}, public")
        for f in VARIANTS[variant]:
            cur.execute((SQL / f).read_text(encoding="utf-8"))
    return schema
