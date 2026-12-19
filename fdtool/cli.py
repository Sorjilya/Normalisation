"""Командная строка: python -m fdtool <команда> файл.json"""
from __future__ import annotations

import argparse
import sys

from .bcnf import STRATEGIES
from .closure import closure
from .keys import candidate_keys
from .cover import minimal_cover
from .model import Schema, attrs, fmt_set
from .report import format_report


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="fdtool", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("analyze", help="полный отчёт по схеме")
    a.add_argument("file")
    a.add_argument("--strategy", choices=STRATEGIES, default="min_lhs")
    a.add_argument("-v", "--verbose", action="store_true", help="показать шаги алгоритмов")

    c = sub.add_parser("closure", help="замыкание множества атрибутов")
    c.add_argument("file")
    c.add_argument("attrs")

    k = sub.add_parser("keys", help="ключи-кандидаты и минимальное покрытие")
    k.add_argument("file")

    w = sub.add_parser("serve", help="веб-интерфейс с пошаговым решением")
    w.add_argument("--host", default="127.0.0.1")
    w.add_argument("--port", type=int, default=8000)

    args = p.parse_args(argv)
    if args.cmd == "serve":
        from .web import serve
        serve(args.host, args.port)
        return 0
    schema = Schema.load(args.file)
    if args.cmd == "analyze":
        print(format_report(schema, args.strategy, args.verbose))
    elif args.cmd == "closure":
        x = attrs(args.attrs)
        print(f"{fmt_set(x)}⁺ = {fmt_set(closure(x, schema.fds))}")
    else:
        cover = minimal_cover(schema.fds)
        print("Минимальное покрытие:", "; ".join(map(str, cover)) or "пусто")
        print("Ключи:", ", ".join(fmt_set(k) for k in candidate_keys(schema.attributes, cover)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
