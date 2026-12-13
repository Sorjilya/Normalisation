"""Сводный анализ схемы и декомпозиции + текстовый отчёт."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .bcnf import STRATEGIES, bcnf_decompose, bcnf_plus_preserve
from .bernstein import DecompResult, synthesize_3nf
from .cover import minimal_cover
from .keys import candidate_keys, classify_attributes
from .lossless import is_lossless
from .model import FD, Schema, fmt_set
from .normal_forms import check_2nf, check_3nf, check_bcnf, highest_normal_form
from .preserve import lost_fds
from .projection import ProjectionTooLarge, project_fds


@dataclass
class DecompAnalysis:
    schemas: list
    covers_attributes: bool
    lossless: bool
    preserved: bool
    lost: list = field(default_factory=list)
    normal_forms: list = field(default_factory=list)  # по одной на подсхему


def analyze_decomposition(schema: Schema, schemas, max_proj_attrs: int = 16) -> DecompAnalysis:
    schemas = [frozenset(s) for s in schemas]
    cover = minimal_cover(schema.fds)
    covers = frozenset().union(*schemas) == schema.attributes if schemas else False
    lost = lost_fds(cover, schemas)
    nfs = []
    for r in schemas:
        try:
            nfs.append(highest_normal_form(r, project_fds(r, schema.fds, max_attrs=max_proj_attrs)))
        except ProjectionTooLarge:
            nfs.append("н/д")
    return DecompAnalysis(
        schemas=schemas, covers_attributes=covers,
        lossless=is_lossless(schema.attributes, schema.fds, schemas) if covers else False,
        preserved=not lost, lost=lost, normal_forms=nfs)


def _yn(v: bool) -> str:
    return "да" if v else "НЕТ"


def format_decomposition(schema: Schema, res: DecompResult) -> list:
    a = analyze_decomposition(schema, res.schemas)
    lines = [f"■ {res.name}"]
    for i, (r, nf) in enumerate(zip(a.schemas, a.normal_forms), 1):
        lines.append(f"   R{i}({fmt_set(r)})  — {nf}")
    lines.append(f"   без потерь: {_yn(a.lossless)}; зависимости сохранены: {_yn(a.preserved)}")
    if a.lost:
        lines.append("   потеряны: " + "; ".join(map(str, a.lost)))
    return lines


def format_report(schema: Schema, strategy: str = "min_lhs", verbose: bool = False) -> str:
    cover = minimal_cover(schema.fds)
    keys = candidate_keys(schema.attributes, cover)
    cls = classify_attributes(schema.attributes, cover)
    out = [f"Схема: {schema}", "",
           "Минимальное покрытие: " + ("; ".join(map(str, cover)) or "пусто"),
           "Ключи-кандидаты: " + ", ".join(fmt_set(k) for k in keys),
           f"Атрибуты: только слева — {fmt_set(cls['left_only'])}; только справа — "
           f"{fmt_set(cls['right_only'])}; в обеих частях — {fmt_set(cls['both'])}; "
           f"вне ФЗ — {fmt_set(cls['none'])}",
           f"Наивысшая нормальная форма: {highest_normal_form(schema.attributes, cover)}"]
    for check in (check_2nf, check_3nf, check_bcnf):
        for v in check(schema.attributes, cover):
            out.append(f"  нарушение {v}")
    out.append("")
    results = [synthesize_3nf(schema), bcnf_decompose(schema, strategy)]
    if not analyze_decomposition(schema, results[1].schemas).preserved:
        results.append(bcnf_plus_preserve(schema, strategy))
    for res in results:
        out.extend(format_decomposition(schema, res))
        if verbose:
            out.extend("      · " + s for s in res.steps)
        out.append("")
    return "\n".join(out)
