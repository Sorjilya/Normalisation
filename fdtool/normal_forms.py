"""Проверка 2НФ, 3НФ и НФБК с указанием нарушающих ФЗ.

Во всех функциях ФЗ должны быть заданы над множеством атрибутов `universe`
(для подсхемы — после проекции, см. projection.project_fds)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .closure import closure
from .keys import candidate_keys, prime_attributes
from .model import FD, fmt_set


@dataclass(frozen=True)
class Violation:
    form: str
    fd: FD
    reason: str

    def __str__(self) -> str:
        return f"[{self.form}] {self.fd}: {self.reason}"


def check_bcnf(universe: Iterable[str], fds: Iterable[FD]) -> list:
    universe = frozenset(universe)
    fds = list(fds)
    out = []
    for fd in fds:
        if fd.is_trivial():
            continue
        if not universe <= closure(fd.lhs, fds):
            out.append(Violation("НФБК", fd, f"детерминант {fmt_set(fd.lhs)} не является надключом"))
    return out


def check_3nf(universe: Iterable[str], fds: Iterable[FD]) -> list:
    universe = frozenset(universe)
    fds = list(fds)
    prime = prime_attributes(candidate_keys(universe, fds))
    out = []
    for fd in fds:
        if universe <= closure(fd.lhs, fds):
            continue
        for a in sorted(fd.rhs - fd.lhs):
            if a not in prime:
                out.append(Violation(
                    "3НФ", FD(fd.lhs, frozenset([a])),
                    f"{fmt_set(fd.lhs)} не надключ и {a} не входит ни в один ключ"))
    return out


def check_2nf(universe: Iterable[str], fds: Iterable[FD]) -> list:
    """Частичная зависимость: непростой атрибут зависит от части ключа."""
    universe = frozenset(universe)
    fds = list(fds)
    keys = candidate_keys(universe, fds)
    prime = prime_attributes(keys)
    out = []
    for key in keys:
        if len(key) < 2:
            continue
        for a in sorted(key):
            part = key - {a}
            gained = (closure(part, fds) - part) - prime
            for b in sorted(gained):
                out.append(Violation(
                    "2НФ", FD(part, frozenset([b])),
                    f"{b} зависит от части ключа {fmt_set(key)}"))
    return out


def highest_normal_form(universe: Iterable[str], fds: Iterable[FD]) -> str:
    """Наивысшая из НФБК / 3НФ / 2НФ / 1НФ (атомарность атрибутов предполагается)."""
    universe, fds = frozenset(universe), list(fds)
    if not check_bcnf(universe, fds):
        return "НФБК"
    if not check_3nf(universe, fds):
        return "3НФ"
    if not check_2nf(universe, fds):
        return "2НФ"
    return "1НФ"
