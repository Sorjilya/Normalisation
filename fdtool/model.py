"""Базовые типы: функциональная зависимость (FD) и схема отношения (Schema)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


def attrs(spec, known=None) -> frozenset:
    """Преобразует запись множества атрибутов во frozenset.

    "AB" -> {A, B}; "street city" или "street,city" -> {street, city};
    любой итерируемый объект строк возвращается как множество.
    Если `known` (множество имён атрибутов схемы) задано и строка без
    разделителей целиком совпадает с одним из имён ("zip"), это один атрибут.
    """
    if isinstance(spec, str):
        spec = spec.strip()
        if "," in spec or " " in spec:
            return frozenset(t for t in spec.replace(",", " ").split() if t)
        if known is not None and spec in known:
            return frozenset([spec])
        return frozenset(spec)
    return frozenset(spec)


def fmt_set(s: Iterable[str]) -> str:
    items = sorted(s)
    if not items:
        return "∅"
    if all(len(a) == 1 for a in items):
        return "".join(items)
    return ",".join(items)


@dataclass(frozen=True)
class FD:
    """Функциональная зависимость lhs -> rhs."""

    lhs: frozenset
    rhs: frozenset

    def __post_init__(self):
        object.__setattr__(self, "lhs", frozenset(self.lhs))
        object.__setattr__(self, "rhs", frozenset(self.rhs))

    @classmethod
    def parse(cls, text: str, known=None) -> "FD":
        for sep in ("->", "→"):
            if sep in text:
                left, right = text.split(sep, 1)
                return cls(attrs(left, known), attrs(right, known))
        raise ValueError(f"Не найден разделитель '->' в {text!r}")

    @property
    def attributes(self) -> frozenset:
        return self.lhs | self.rhs

    def is_trivial(self) -> bool:
        return self.rhs <= self.lhs

    def __str__(self) -> str:
        return f"{fmt_set(self.lhs)} → {fmt_set(self.rhs)}"

    def sort_key(self):
        return (sorted(self.lhs), sorted(self.rhs))


def parse_fds(items: Iterable, known=None) -> tuple:
    out = []
    for it in items:
        if isinstance(it, FD):
            out.append(it)
        elif isinstance(it, str):
            out.append(FD.parse(it, known))
        else:
            lhs, rhs = it
            out.append(FD(attrs(lhs, known), attrs(rhs, known)))
    return tuple(out)


@dataclass(frozen=True)
class Schema:
    """Схема отношения R(U, F)."""

    attributes: frozenset
    fds: tuple
    name: str = "R"

    def __post_init__(self):
        object.__setattr__(self, "attributes", frozenset(self.attributes))
        object.__setattr__(self, "fds", tuple(self.fds))
        for fd in self.fds:
            if not fd.attributes <= self.attributes:
                extra = fmt_set(fd.attributes - self.attributes)
                raise ValueError(f"ФЗ {fd} использует неизвестные атрибуты: {extra}")

    @classmethod
    def make(cls, attributes, fds, name: str = "R") -> "Schema":
        universe = attrs(attributes)
        return cls(universe, parse_fds(fds, universe), name)

    @classmethod
    def from_dict(cls, d: dict) -> "Schema":
        return cls.make(d["attributes"], d.get("fds", []), d.get("name", "R"))

    @classmethod
    def load(cls, path) -> "Schema":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "attributes": sorted(self.attributes),
            "fds": [[sorted(f.lhs), sorted(f.rhs)] for f in self.fds],
        }

    def __str__(self) -> str:
        fds = "; ".join(str(f) for f in self.fds)
        return f"{self.name}({fmt_set(self.attributes)}), F = {{{fds}}}"
