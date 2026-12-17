# Этап 5: практический пример на PostgreSQL

Отчёт: `docs/PG_CASE.md`. Здесь — как воспроизвести.

## Подготовка

```bash
pip install "psycopg[binary]" matplotlib     # клиент и графики
docker compose up -d                          # PostgreSQL 16 (bench/bench, БД fdbench)
export PG_DSN=postgresql://bench:bench@localhost/fdbench   # по умолчанию уже такой
```

Нужна роль с правом `CREATE EXTENSION` (суперпользователь): `btree_gist` ставится из `sql/r3.sql`.

## Запуск

```bash
python -m pg_case.demo                  # что принимает/отвергает СУБД, гонка -> results/demo.json
pg_case/run_case.sh 100000 10 3 10      # N, k, повторов загрузки, раундов замера
python -m pg_case.summarize             # results/summary.csv
python -m pg_case.plots                 # results/fig_pg_n*.png
```

Полная сетка отчёта: N ∈ {100000, 1000000} × k ∈ {2, 10, 100}. Для N=10⁶ шаги `run_case.sh`
занимают несколько минут; запускайте по одной паре (n, k). Каждый запуск `run_case.sh`
*перезагружает* данные: замер меняет таблицы, поэтому повторять `measure` без `load` нельзя.

## Структура

| Файл | Назначение |
|---|---|
| `sql/*.sql` | схемы пяти вариантов (t0, n0, n1, n2, n3) |
| `gen.py` | генератор данных, согласованных с AB→C и C→B |
| `demo.py` | последовательные нарушения и гонка двух транзакций |
| `bench.py` | `load` (время и размер) и `measure` (чередующиеся раунды) |
| `summarize.py`, `plots.py` | медианы/IQR и графики |
| `results/` | `load.csv`, `rounds.csv` (сырые раунды), `summary.csv`, графики, `demo.json` |

## Методические замечания

* Режим планов задаётся только на время Q2 (`force_custom_plan` / `force_generic_plan`); для остального —
  по умолчанию. Глобальный `force_custom_plan` замедляет триггеры (plpgsql перепланирует запросы на каждой строке).
* Шум общей машины велик, поэтому — чередующиеся раунды и медианы (см. отчёт, раздел 3).
