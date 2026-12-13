"""Синтез схемы в 3НФ (алгоритм Бернштейна, 1976, в изложении Ульмана)."""
from __future__ import annotations

from dataclasses import dataclass, field

from .cover import group_by_lhs, minimal_cover
from .keys import candidate_keys
from .model import Schema, fmt_set


@dataclass
class DecompResult:
    name: str
    schemas: list
    steps: list = field(default_factory=list)


def remove_contained(schemas: list) -> list:
    """Убирает дубликаты и подсхемы, содержащиеся в других."""
    uniq = list(dict.fromkeys(frozenset(s) for s in schemas))
    keep = [s for s in uniq if not any(s < t for t in uniq)]
    return sorted(keep, key=lambda s: (sorted(s)))


def synthesize_3nf(schema: Schema) -> DecompResult:
    """1) минимальное покрытие; 2) группировка по левой части; 3) по схеме на
    группу; 4) если ни одна схема не содержит ключ — добавить ключ;
    5) удалить схемы, содержащиеся в других.
    Результат: 3НФ, без потерь, с сохранением зависимостей."""
    steps = []
    cover = minimal_cover(schema.fds)
    steps.append("Минимальное покрытие: " + ("; ".join(map(str, cover)) or "пусто"))

    groups = group_by_lhs(cover)
    steps.append("Группы по левой части: " + ("; ".join(map(str, groups)) or "нет"))
    rels = [fd.lhs | fd.rhs for fd in groups]

    keys = candidate_keys(schema.attributes, cover)
    steps.append("Ключи-кандидаты: " + ", ".join(fmt_set(k) for k in keys))
    if not any(k <= r for r in rels for k in keys):
        rels.append(keys[0])
        steps.append(f"Ни одна схема не содержит ключ — добавлена схема ключа {fmt_set(keys[0])}")

    result = remove_contained(rels)
    steps.append("После удаления вложенных схем: " + ", ".join(f"({fmt_set(r)})" for r in result))
    return DecompResult("Бернштейн (3НФ)", result, steps)
