# fdtool

Software part of the research project  
**«Lossless decomposition and dependency preservation: the limits of applicability of normal forms
in relational schema synthesis»** (НИЯУ МИФИ, каф. №22 «Кибернетика»).

> Документация проекта — на русском языке (`docs/`).

## Roadmap

| Stage | Content | Status |
|---|---|---|
| 1 | Project scaffold, technical specification, architecture, data model (`FD`, `Schema`) | ✅ done |
| 2 | Closure, minimal cover, candidate keys, 2NF/3NF/BCNF checks, FD projection | ✅ done |
| 3 | Lossless-join and dependency-preservation tests, Bernstein 3NF, BCNF decomposition, CLI | ⏳ |
| 4 | Experiments: losses on random schemas, complexity, real-world schemas | ⏳ |
| 5 | PostgreSQL case study | ⏳ |
| 6 | Interface and write-up | ⏳ |

## Modules (stages 1–2)

| Module | Content |
|---|---|
| `model` | `FD`, `Schema`, attribute parsing |
| `closure` | attribute closure X⁺ (counter-based, O(\|F\|·\|U\|)), `implies`, `equivalent` |
| `cover` | minimal (canonical) cover |
| `keys` | candidate keys (Lucchesi–Osborn), attribute classification |
| `normal_forms` | 2NF / 3NF / BCNF checks with the violating FDs |
| `projection` | projection of FDs onto a subschema (exponential) |
| `generate` | random schema generator (used by later experiments) |

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest --cov=fdtool
```

See [`docs/TZ.md`](docs/TZ.md) and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
