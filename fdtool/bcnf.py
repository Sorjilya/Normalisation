"""Декомпозиция до НФБК с несколькими стратегиями выбора нарушающей ФЗ."""
from __future__ import annotations

import random
from itertools import combinations
from typing import Iterable, Optional

from .bernstein import DecompResult, remove_contained
from .closure import closure
from .cover import minimal_cover
from .model import FD, Schema, fmt_set
from .preserve import lost_fds

STRATEGIES = ("min_lhs", "max_gain", "random")


def bcnf_violations(z: Iterable[str], fds: Iterable[FD], limit_attrs: int = 18) -> list:
    """Все нарушения НФБК в подсхеме Z: пары (X, gain), где X ⊆ Z,
    gain = (X⁺∩Z)∖X непусто и X⁺ не покрывает Z. Перебор всех X ⊆ Z, поэтому
    не требует явной проекции F на Z. Порядок: по размеру X, затем лексикографически."""
    z = frozenset(z)
    fds = list(fds)
    if len(z) > limit_attrs:
        raise ValueError(f"Подсхема из {len(z)} атрибутов слишком велика для перебора")
    atoms = sorted(z)
    out = []
    for size in range(1, len(atoms)):
        for combo in combinations(atoms, size):
            x = frozenset(combo)
            reach = closure(x, fds) & z
            if reach != z and reach != x:
                out.append((x, reach - x))
    return out


def is_bcnf_subschema(z, fds, limit_attrs: int = 18) -> bool:
    return not bcnf_violations(z, fds, limit_attrs)


def _choose(violations: list, strategy: str, rng: random.Random):
    if strategy == "min_lhs":
        return violations[0]  # перебор идёт по возрастанию |X|
    if strategy == "max_gain":
        return max(violations, key=lambda v: (len(v[1]), -len(v[0])))
    if strategy == "random":
        return rng.choice(violations)
    raise ValueError(f"Неизвестная стратегия {strategy!r}; доступны {STRATEGIES}")


def bcnf_decompose(schema: Schema, strategy: str = "min_lhs", seed: Optional[int] = None,
                   limit_attrs: int = 18) -> DecompResult:
    """Рекурсивное расщепление по нарушающей ФЗ X→Y: R → (X∪Y) и (R∖Y).
    Всегда без потерь (критерий Хита), но зависимости могут теряться."""
    rng = random.Random(seed)
    fds = list(schema.fds)
    work = [schema.attributes]
    done: list = []
    steps = []
    while work:
        z = work.pop(0)
        viol = bcnf_violations(z, fds, limit_attrs)
        if not viol:
            done.append(z)
            continue
        x, gain = _choose(viol, strategy, rng)
        r1, r2 = x | gain, z - gain
        steps.append(f"({fmt_set(z)}) нарушает НФБК по {fmt_set(x)} → {fmt_set(gain)}; "
                     f"расщепление на ({fmt_set(r1)}) и ({fmt_set(r2)})")
        work.extend([r1, r2])
    result = remove_contained(done)
    return DecompResult(f"НФБК ({strategy})", result, steps)


def bcnf_plus_preserve(schema: Schema, strategy: str = "min_lhs", seed: Optional[int] = None,
                       limit_attrs: int = 18) -> DecompResult:
    """НФБК-декомпозиция + добавление схем X∪A для потерянных ФЗ минимального
    покрытия. Результат без потерь и с сохранением зависимостей, но подсхемы
    могут нарушать НФБК (это и есть цена совместности)."""
    base = bcnf_decompose(schema, strategy, seed, limit_attrs)
    cover = minimal_cover(schema.fds)
    lost = lost_fds(cover, base.schemas)
    rels = list(base.schemas)
    steps = list(base.steps)
    for fd in lost:
        rels.append(fd.lhs | fd.rhs)
        steps.append(f"Потеряна {fd}: добавлена схема ({fmt_set(fd.lhs | fd.rhs)})")
    return DecompResult(f"НФБК + восстановление ФЗ ({strategy})", remove_contained(rels), steps)
