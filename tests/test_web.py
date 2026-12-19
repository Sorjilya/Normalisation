import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from fdtool import closure, closure_steps
from fdtool.lossless import chase_lossless
from fdtool.web import MAX_ATTRS, Handler, InputError, examples, solve

from .conftest import ABC


def test_closure_steps_matches_closure(rnd):
    for x in ("A", "AB", "C"):
        xs = frozenset(x) & rnd.attributes
        steps = closure_steps(xs, rnd.fds)
        got = set(xs).union(*[add for _, add in steps]) if steps else set(xs)
        assert frozenset(got) == closure(xs, rnd.fds)
        # каждый шаг действительно что-то добавляет, и добавленное не повторяется
        seen = set(xs)
        for fd, add in steps:
            assert fd.lhs <= seen and add and not (add & seen)
            seen |= add


def test_chase_snapshots_consistent():
    res = chase_lossless(ABC.attributes, ABC.fds, [frozenset("AC"), frozenset("BC")])
    assert len(res.snapshots) == len(res.trace) + 1
    assert res.lossless
    assert any(all(v == "a" for v in row) for row in res.snapshots[-1])
    assert not any(all(v == "a" for v in row) for row in res.snapshots[0])


def test_solve_abc_classic():
    r = solve({"attributes": "ABC", "fds": "AB -> C\nC -> B", "closure_of": "AB", "custom": "AC; BC"})
    assert r["keys"] == ["AB", "AC"]
    assert r["nf"]["highest"] == "3НФ"
    names = [d["name"] for d in r["decompositions"]]
    assert names[0].startswith("Бернштейн") and len(names) == 3   # НФБК теряет ФЗ -> третий вариант
    bern, bcnf, plus = r["decompositions"]
    assert bern["lossless"] and bern["preserved"]
    assert bcnf["lossless"] and not bcnf["preserved"] and bcnf["lost"] == ["AB → C"]
    assert plus["lossless"] and plus["preserved"]
    assert r["closure"]["result"] == "ABC" and r["closure"]["steps"][0]["fd"] == "AB → C"
    assert r["custom"]["lossless"] is True and r["custom"]["preserved"] is False
    json.dumps(r)                                                  # ответ сериализуем


def test_solve_custom_not_covering():
    r = solve({"attributes": "ABC", "fds": "AB -> C", "custom": "AB"})
    assert r["custom"]["covers"] is False and r["custom"]["lossless"] is False and r["custom"]["chase"] is None


@pytest.mark.parametrize("data", [
    {"attributes": "", "fds": ""},
    {"attributes": "ABC", "fds": "AB => C"},
    {"attributes": "ABC", "fds": "AB -> Z"},
    {"attributes": "ABC", "fds": "", "custom": "AZ"},
    {"attributes": "ABC", "fds": "", "strategy": "nope"},
    {"attributes": "ABCDEFGHIJKLMNOP", "fds": ""},
])
def test_solve_input_errors(data):
    with pytest.raises(InputError):
        solve(data)


def test_max_attrs_boundary_is_fast():
    names = "ABCDEFGHIJKL"[:MAX_ATTRS]
    fds = "\n".join(f"{names[i]}{names[(i + 1) % MAX_ATTRS]} -> {names[(i + 2) % MAX_ATTRS]}" for i in range(MAX_ATTRS))
    assert solve({"attributes": names, "fds": fds})["decompositions"]


def test_examples_load():
    ex = examples()
    assert ex and all(e["attributes"] and e["fds"] for e in ex)


def test_http_roundtrip():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        page = urllib.request.urlopen(base + "/").read().decode()
        assert "<title>fdtool" in page
        req = urllib.request.Request(base + "/api/solve", data=json.dumps(
            {"attributes": "ABC", "fds": "AB -> C\nC -> B"}).encode(), method="POST")
        assert json.load(urllib.request.urlopen(req))["keys"] == ["AB", "AC"]
        bad = urllib.request.Request(base + "/api/solve", data=b'{"attributes": ""}', method="POST")
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(bad)
        assert e.value.code == 400
    finally:
        srv.shutdown()
        srv.server_close()
