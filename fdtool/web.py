"""Веб-интерфейс: пошаговое решение по схеме и ФЗ.

Запуск: ``python -m fdtool serve`` (стандартная библиотека, без зависимостей).
``solve()`` — чистая функция «условие → решение в виде словаря», её же использует тест.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .bcnf import STRATEGIES, bcnf_decompose, bcnf_plus_preserve
from .bernstein import synthesize_3nf
from .closure import closure, closure_steps
from .cover import group_by_lhs, remove_extraneous_lhs, remove_redundant, split_rhs, minimal_cover
from .keys import candidate_keys, classify_attributes
from .lossless import chase_lossless, is_lossless
from .model import FD, Schema, attrs, fmt_set
from .normal_forms import check_2nf, check_3nf, check_bcnf, highest_normal_form
from .preserve import lost_fds
from .projection import ProjectionTooLarge, project_fds
from .report import analyze_decomposition
from .web_ui import PAGE

MAX_ATTRS = 12          # точный перебор подмножеств: 2^12 на каждом шаге ещё быстр
EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


class InputError(ValueError):
    """Ошибка условия: сообщение показывается пользователю как есть."""


def _fds(items) -> list:
    return [str(f) for f in items]


def _parse_schema(data: dict) -> Schema:
    raw_attrs = (data.get("attributes") or "").strip()
    if not raw_attrs:
        raise InputError("Укажите атрибуты, например: ABC или id, name, city")
    try:
        universe = attrs(raw_attrs)
    except Exception as e:          # noqa: BLE001 — любое сообщение парсера годится для показа
        raise InputError(f"Не удалось разобрать атрибуты: {e}") from e
    if len(universe) > MAX_ATTRS:
        raise InputError(f"Для пошагового решения допустимо не более {MAX_ATTRS} атрибутов "
                         f"(точный перебор подмножеств). Больше — через `python -m fdtool analyze`.")
    lines = [ln.strip() for ln in (data.get("fds") or "").replace(";", "\n").splitlines() if ln.strip()]
    try:
        return Schema.make(raw_attrs, lines, "R")
    except Exception as e:          # noqa: BLE001
        raise InputError(f"Не удалось разобрать зависимости: {e}") from e


def _subschemas(text: str, universe: frozenset) -> list:
    out = []
    for part in (text or "").replace("\n", ";").split(";"):
        part = part.strip()
        if part:
            try:
                s = attrs(part, universe)
            except Exception as e:  # noqa: BLE001
                raise InputError(f"Подсхема «{part}»: {e}") from e
            if not s <= universe:
                raise InputError(f"Подсхема «{part}» содержит атрибуты вне R")
            out.append(frozenset(s))
    return out


def _nf_block(universe, fds) -> dict:
    viol = []
    for form, check in (("2НФ", check_2nf), ("3НФ", check_3nf), ("НФБК", check_bcnf)):
        viol += [{"form": form, "text": str(v)} for v in check(universe, fds)]
    return {"highest": highest_normal_form(universe, fds), "violations": viol}


def _decomposition(schema: Schema, name: str, schemas, steps) -> dict:
    a = analyze_decomposition(schema, schemas)
    cols = sorted(schema.attributes)
    chase = chase_lossless(schema.attributes, schema.fds, schemas) if a.covers_attributes else None
    parts = []
    for r, nf in zip(a.schemas, a.normal_forms):
        try:
            fds = _fds(project_fds(r, schema.fds, max_attrs=16))
        except ProjectionTooLarge:
            fds = None
        parts.append({"attrs": fmt_set(r), "nf": nf, "fds": fds})
    return {
        "name": name, "steps": list(steps), "schemas": parts,
        "covers": a.covers_attributes, "lossless": a.lossless, "preserved": a.preserved,
        "lost": _fds(a.lost),
        "chase": None if chase is None else {
            "columns": cols, "rows_names": [fmt_set(r) for r in a.schemas],
            "snapshots": chase.snapshots, "trace": chase.trace, "lossless": chase.lossless},
    }


def solve(data: dict) -> dict:
    """Условие {attributes, fds, strategy, closure_of, custom} → решение."""
    schema = _parse_schema(data)
    strategy = data.get("strategy") or "min_lhs"
    if strategy not in STRATEGIES:
        raise InputError(f"Неизвестная стратегия: {strategy}")
    universe = schema.attributes

    # 1. минимальное покрытие по фазам
    s1 = list(dict.fromkeys(split_rhs(sorted(schema.fds, key=FD.sort_key))))
    s2 = list(dict.fromkeys(remove_extraneous_lhs(s1)))
    s3 = remove_redundant(s2)
    cover = minimal_cover(schema.fds)
    phases = [
        {"title": "Правые части из одного атрибута", "fds": _fds(s1)},
        {"title": "Без лишних атрибутов слева", "fds": _fds(s2)},
        {"title": "Без избыточных зависимостей", "fds": _fds(s3)},
    ]

    keys = candidate_keys(universe, cover)
    cls = classify_attributes(universe, cover)
    out = {
        "schema": {"attributes": fmt_set(universe), "fds": _fds(schema.fds)},
        "cover": {"phases": phases, "final": _fds(cover)},
        "keys": [fmt_set(k) for k in keys],
        "classes": {k: fmt_set(v) for k, v in cls.items()},
        "nf": _nf_block(universe, cover),
        "closure": None, "decompositions": [], "custom": None,
    }

    if (data.get("closure_of") or "").strip():
        try:
            x = attrs(data["closure_of"], universe)
        except Exception as e:      # noqa: BLE001
            raise InputError(f"Замыкание: {e}") from e
        if not x <= universe:
            raise InputError("Замыкание: атрибуты вне R")
        out["closure"] = {
            "x": fmt_set(x), "result": fmt_set(closure(x, cover)),
            "steps": [{"fd": str(fd), "added": fmt_set(add)} for fd, add in closure_steps(x, cover)]}

    # 2. декомпозиции
    b = synthesize_3nf(schema)
    n = bcnf_decompose(schema, strategy)
    results = [b, n]
    if not analyze_decomposition(schema, n.schemas).preserved:
        results.append(bcnf_plus_preserve(schema, strategy))
    for res in results:
        out["decompositions"].append(_decomposition(schema, res.name, res.schemas, res.steps))

    # 3. «моя декомпозиция»
    mine = _subschemas(data.get("custom"), universe)
    if mine:
        out["custom"] = _decomposition(schema, "Ваша декомпозиция", mine,
                                       ["Подсхемы заданы пользователем"])
    return out


def examples() -> list:
    out = []
    for f in sorted(EXAMPLES.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            names = d["attributes"]
            out.append({"id": f.stem, "name": f.stem.replace("_", " "),
                        "attributes": "".join(names) if all(len(x) == 1 for x in names) else ", ".join(names),
                        "fds": "\n".join(d.get("fds", []))})
        except Exception:           # noqa: BLE001 — битый пример не должен ронять интерфейс
            continue
    return out


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def do_GET(self):  # noqa: N802
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path == "/api/examples":
            self._json(200, examples())
        else:
            self._json(404, {"error": "не найдено"})

    def do_POST(self):  # noqa: N802
        if self.path != "/api/solve":
            return self._json(404, {"error": "не найдено"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > 100_000:
                raise InputError("Условие слишком большое")
            self._json(200, solve(json.loads(self.rfile.read(size) or b"{}")))
        except InputError as e:
            self._json(400, {"error": str(e)})
        except json.JSONDecodeError:
            self._json(400, {"error": "Некорректный JSON"})
        except Exception as e:      # noqa: BLE001
            self._json(500, {"error": f"Внутренняя ошибка: {e}"})

    def log_message(self, *args):   # тишина в консоли
        pass


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    srv = ThreadingHTTPServer((host, port), Handler)
    print(f"fdtool: http://{host}:{port}  (Ctrl+C — остановить)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
