from pathlib import Path

from fdtool.cli import main
from fdtool.report import analyze_decomposition, format_report

from .conftest import ABC

EX = Path(__file__).parent.parent / "examples"


def test_analyze_decomposition():
    a = analyze_decomposition(ABC, ["AC", "BC"])
    assert a.lossless and not a.preserved and a.normal_forms == ["НФБК", "НФБК"]
    b = analyze_decomposition(ABC, ["AB"])
    assert not b.covers_attributes and not b.lossless


def test_report_text():
    txt = format_report(ABC, verbose=True)
    assert "Ключи-кандидаты: AB, AC" in txt
    assert "потеряны: AB → C" in txt


def test_cli(capsys):
    assert main(["analyze", str(EX / "abc_classic.json")]) == 0
    assert "Наивысшая нормальная форма: 3НФ" in capsys.readouterr().out
    assert main(["closure", str(EX / "abc_classic.json"), "C"]) == 0
    assert "C⁺ = BC" in capsys.readouterr().out
    assert main(["keys", str(EX / "address.json")]) == 0
    assert "Ключи" in capsys.readouterr().out


def test_all_examples_run(capsys):
    for f in EX.glob("*.json"):
        assert main(["analyze", str(f)]) == 0
