# Архитектура

```
              model (FD, Schema)
                    │
        closure ────┼──── cover
           │        │        │
           ├──── keys ───────┤
           │        │        │
      projection  normal_forms
           │        │
  ┌────────┴──┐  ┌──┴────────────┐
  │ preserve  │  │ lossless      │
  └────┬──────┘  └──────┬────────┘
       └────┬───────────┘
   bernstein / bcnf  ── DecompResult
            │
        report ── cli
   exhaustive, generate  (инструменты исследования)
```

## Принципы
* Атрибутные множества — `frozenset[str]`; ФЗ и схемы — неизменяемые dataclass.
* Алгоритмы — чистые функции без глобального состояния.
* `DecompResult(name, schemas, steps)`: результат + человекочитаемая трассировка.
* ФЗ, передаваемые в `candidate_keys`, `check_*`, определены над проверяемым множеством
  атрибутов; для подсхем сначала `project_fds`. Исключение — `bcnf_violations`
  и `is_bcnf_subschema`: они работают с глобальным F и не требуют проекции.

## Сложность
| Операция | Оценка |
|---|---|
| `closure` | O(|F|·|U|) |
| `minimal_cover` | полином |
| `candidate_keys` | полином от входа и числа ключей (их может быть 2^(n/2)) |
| `fd_preserved` (Бири–Хониман) | полином |
| `project_fds`, `bcnf_violations` | O(2^|Z|) замыканий |
| `chase_lossless` | полином от размера таблицы |

## Расширение на этапы 4–6
* Эксперименты (этап 4, реализовано): пакет `experiments/` — `series_a` (потери ФЗ, эталон перебором), `series_b` (сложность), `series_c` + `ddl` (реальные схемы), `plots`, `run_all`; результаты в `experiments/results/`, разобранные схемы в `experiments/data/`.
* PostgreSQL: генерация DDL из `DecompResult.schemas` (будет добавлено).
* Интерфейс: `report.analyze_decomposition` и `steps`/`trace` уже отдают всё нужное.
