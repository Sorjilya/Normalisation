"""Проверка декомпозиции на отсутствие потерь при соединении."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from .closure import closure
from .model import FD, fmt_set


def heath_binary(universe: Iterable[str], fds: Iterable[FD], r1: Iterable[str], r2: Iterable[str]) -> bool:
    """Критерий Хита: {R1, R2} без потерь ⇔ (R1∩R2) → (R1∖R2) или (R1∩R2) → (R2∖R1) ∈ F⁺."""
    universe, r1, r2 = frozenset(universe), frozenset(r1), frozenset(r2)
    if r1 | r2 != universe:
        return False
    c = closure(r1 & r2, fds)
    return (r1 - r2) <= c or (r2 - r1) <= c


@dataclass
class ChaseResult:
    lossless: bool
    rows: list
    trace: list = field(default_factory=list)
    # снимки таблицы: [0] — начальная, [i] — после i-го шага trace (строки как списки символов)
    snapshots: list = field(default_factory=list)


def _sym(s) -> str:
    return "a" if s[0] == 0 else f"b{s[1] + 1}"


def chase_lossless(universe: Iterable[str], fds: Iterable[FD], schemas: Iterable[Iterable[str]]) -> ChaseResult:
    """Табличный тест (chase) для произвольного числа подсхем
    (Aho, Beeri, Ullman, 1979). Строка i — подсхема Rᵢ; (0,0) — выделенный
    символ, (1,i) — невыделенный. ФЗ приводят символы к равным; без потерь ⇔
    в итоге есть строка из одних выделенных символов."""
    universe = frozenset(universe)
    fds = list(fds)
    schemas = [frozenset(s) for s in schemas]
    cols = sorted(universe)
    if frozenset().union(*schemas) != universe:
        return ChaseResult(False, [], ["Подсхемы не покрывают все атрибуты"])

    rows = [{a: ((0, 0) if a in s else (1, i)) for a in cols} for i, s in enumerate(schemas)]
    trace = []
    snapshots = [[[_sym(r[a]) for a in cols] for r in rows]]
    changed = True
    while changed:
        changed = False
        for fd in fds:
            lhs = sorted(fd.lhs)
            groups: dict = {}
            for idx, row in enumerate(rows):
                groups.setdefault(tuple(row[a] for a in lhs), []).append(idx)
            for members in groups.values():
                if len(members) < 2:
                    continue
                for a in sorted(fd.rhs - fd.lhs):
                    vals = {rows[i][a] for i in members}
                    if len(vals) > 1:
                        win = min(vals)
                        for lose in vals - {win}:
                            for r in rows:
                                if r[a] == lose:
                                    r[a] = win
                        trace.append(
                            f"{fd}: строки {[i + 1 for i in members]} совпали на {fmt_set(fd.lhs)}, "
                            f"столбец {a} → символ {_sym(win)}")
                        snapshots.append([[_sym(r[c]) for c in cols] for r in rows])
                        changed = True
    ok = any(all(v == (0, 0) for v in r.values()) for r in rows)
    return ChaseResult(ok, rows, trace, snapshots)


def is_lossless(universe, fds, schemas) -> bool:
    schemas = [frozenset(s) for s in schemas]
    if len(schemas) == 2:
        return heath_binary(universe, fds, *schemas)
    return chase_lossless(universe, fds, schemas).lossless
