# fdtool

Software part of the research project  
**«Lossless decomposition and dependency preservation: the limits of applicability of normal forms in relational schema synthesis»** (НИЯУ МИФИ, каф. №22 «Кибернетика»).

## Roadmap

| Stage | Content | Status |
|---|---|---|
| 1 | Project scaffold, technical specification, architecture, data model | ✅ done |
| 2 | Closure, minimal cover, candidate keys, 2NF/3NF/BCNF checks, FD projection | ✅ done |
| 3 | Lossless-join and dependency-preservation tests, Bernstein 3NF, BCNF decomposition, CLI | ✅ done |
| 4 | Experiments: losses on random schemas, exhaustive ground truth, complexity, real-world schemas | ✅ done |
| 5 | PostgreSQL case study (`pg_case/`, `docs/PG_CASE.md`) | ✅ done |
| 6 | Interface and write-up | 🔶 web interface done; chapters 3–5 of the write-up, slides and demo script — next |


Реализованы этапы 1–5 плана: окружение и ТЗ, ядро теории ФЗ, алгоритмы декомпозиции, эксперименты,
практический пример на PostgreSQL (`pg_case/`, отчёт — `docs/PG_CASE.md`). Интерфейс и пояснительная записка (этап 6) — следующие.

## Эксперименты (этап 4)

Подробный отчёт с таблицами и выводами — [`docs/EXPERIMENTS.md`](docs/EXPERIMENTS.md);
сырые данные и графики — `experiments/results/`.

```bash
pip install -e ".[dev,experiments]"
python -m experiments.run_all --quick     # проверка за несколько секунд
python -m experiments.run_all             # полный прогон (~3 мин)
python -m experiments.fetch_schemas       # заново скачать DDL Chinook/Sakila/Northwind/TPC-H
```

Главное: на случайных схемах вне НФБК декомпозиция теряет ФЗ в 79,8 % случаев; у 33–40 % малых схем
(n = 3…5) декомпозиции «НФБК + без потерь + с сохранением ФЗ» не существует вообще; на реальных
учебных схемах (48 таблиц) перекрывающихся ключей нет, и нормализация воспроизводит исходный дизайн.

## Установка и запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"          # зависимостей времени выполнения нет (только stdlib)
pytest --cov=fdtool              # 2457 тестов, покрытие 98,6 %

python -m fdtool analyze examples/abc_classic.json -v
python -m fdtool closure examples/abc_classic.json C
python -m fdtool keys    examples/address.json
```

## Веб-интерфейс (этап 6)

```bash
python -m fdtool serve            # http://127.0.0.1:8000, только стандартная библиотека
python -m fdtool serve --port 9000
```

Вводятся атрибуты и зависимости (по одной в строке: `AB -> C`). Интерфейс показывает решение по шагам:
минимальное покрытие по фазам, ключи и классификацию атрибутов, нарушения 2НФ/3НФ/НФБК,
замыкание заданного множества, три декомпозиции (Бернштейн, НФБК, НФБК с восстановлением ФЗ) и
**таблицу chase**, которую можно листать по шагам. Можно проверить и собственную декомпозицию
(подсхемы через `;`). Списки шагов включаются в режим «Идти по шагам» для демонстрации.
Ограничение: не более 12 атрибутов (точный перебор подмножеств); для больших схем — `python -m fdtool analyze`.
Решение собирает `fdtool.web.solve()` — чистая функция «условие → словарь», на неё опираются тесты.

## Формат схемы (JSON)

```json
{"name": "R", "attributes": ["A", "B", "C"], "fds": ["AB -> C", "C -> B"]}
```

Атрибуты — односимвольные ("AB" = {A, B}) или многосимвольные, разделённые
пробелом/запятой ("street city -> zip"). Одиночный токен, совпадающий с именем
атрибута схемы ("zip"), считается одним атрибутом.

## API

```python
from fdtool import Schema, synthesize_3nf, bcnf_decompose, lost_fds, is_lossless

s = Schema.make("ABC", ["AB -> C", "C -> B"])
r = bcnf_decompose(s, strategy="min_lhs")     # min_lhs | max_gain | random
is_lossless(s.attributes, s.fds, r.schemas)   # True
lost_fds(s.fds, r.schemas)                    # [AB → C]
```

## Модули

| Модуль | Содержание | Раздел ПЗ |
|---|---|---|
| `model` | `FD`, `Schema`, разбор записи | 2.1 |
| `closure` | замыкание X⁺ (счётчики), `implies`, `equivalent` | 1.1, 2.1 |
| `cover` | минимальное покрытие | 2.1 |
| `keys` | ключи-кандидаты (Лукчези–Осборн), классификация атрибутов | 2.1 |
| `normal_forms` | 2НФ, 3НФ, НФБК с указанием нарушений | 1.2 |
| `projection` | проекция ФЗ на подсхему (экспоненциальна) | 2.1 |
| `lossless` | критерий Хита, chase (табличный тест) | 2.2 |
| `preserve` | Бири–Хониман и «наивная» проверка | 2.3 |
| `bernstein` | синтез 3НФ | 1.3, 2.4 |
| `bcnf` | декомпозиция до НФБК (3 стратегии), НФБК + восстановление ФЗ | 1.3, 2.4 |
| `exhaustive` | полный перебор декомпозиций малых схем (эталон) | 2.4 |
| `generate` | генератор случайных схем (для этапа 4) | — |
| `report` | сводный анализ и текстовый отчёт | — |

## Что проверяют тесты

* замыкание, ключи, покрытие, проекция сверяются с перебором на 150 случайных схемах;
* Бири–Хониман == наивная проверка (150 схем × 4 декомпозиции);
* chase == критерий Хита на бинарных декомпозициях;
* Бернштейн: на каждой схеме результат в 3НФ, без потерь, с сохранением ФЗ;
* НФБК-декомпозиция (все стратегии): подсхемы в НФБК, без потерь;
* **теорема о несовместности** (R(A,B,C), {AB→C, C→B}) подтверждена полным перебором
  всех декомпозиций: ни одна не является одновременно НФБК, без потерь и с сохранением ФЗ.

## Ограничения

* Проекция ФЗ и поиск нарушений НФБК перебирают подмножества: по умолчанию
  лимит 18 атрибутов в подсхеме (`ProjectionTooLarge` / `ValueError`).
  Это свойство задачи (проверка НФБК подсхемы вычислительно сложна), а не недоработка.
* Реализованы только функциональные зависимости (4НФ/5НФ — вне объёма работы).

## Источники алгоритмов

* Armstrong W. W. Dependency structures of data base relationships. IFIP, 1974.
* Bernstein P. A. Synthesizing third normal form relations from functional dependencies. ACM TODS, 1976.
* Lucchesi C. L., Osborn S. L. Candidate keys for relations. JCSS, 1978.
* Aho A. V., Beeri C., Ullman J. D. The theory of joins in relational databases. ACM TODS, 1979.
* Beeri C., Bernstein P. A. Computational problems related to the design of normal form relational schemas. ACM TODS, 1979.
* Beeri C., Honeyman P. Preserving functional dependencies. SIAM J. Comput. 10(3), 1981, 647–656.
