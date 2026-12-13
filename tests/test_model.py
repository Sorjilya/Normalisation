import json

import pytest

from fdtool import FD, Schema, attrs
from fdtool.model import fmt_set


def test_attrs_parsing():
    assert attrs("AB") == frozenset("AB")
    assert attrs("street city") == {"street", "city"}
    assert attrs("a,b") == {"a", "b"}
    assert attrs(["x", "y"]) == {"x", "y"}
    assert attrs("") == frozenset()


def test_fd_parse_and_str():
    fd = FD.parse("AB -> C")
    assert fd.lhs == {"A", "B"} and fd.rhs == {"C"}
    assert str(fd) == "AB → C"
    assert FD.parse("street city → zip").lhs == {"street", "city"}
    with pytest.raises(ValueError):
        FD.parse("AB C")


def test_trivial():
    assert FD.parse("AB -> A").is_trivial()
    assert not FD.parse("A -> B").is_trivial()


def test_schema_validates_attributes():
    with pytest.raises(ValueError):
        Schema.make("AB", ["A -> Z"])


def test_load_roundtrip(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"attributes": ["A", "B"], "fds": ["A -> B"]}), encoding="utf-8")
    s = Schema.load(p)
    assert s.fds[0] == FD.parse("A -> B")
    assert Schema.from_dict(s.to_dict()).fds == s.fds


def test_fmt_set():
    assert fmt_set([]) == "∅"
    assert fmt_set("BA") == "AB"
    assert fmt_set(["city", "zip"]) == "city,zip"
