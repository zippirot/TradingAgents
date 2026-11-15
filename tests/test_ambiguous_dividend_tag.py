"""A dividend tagged in two currencies does not stop the whole company.

Chubb, 2026-11-15 (third list, all four dates): it declares its dividend in Swiss francs and in dollars, so
CommonStockDividendsPerShareDeclared carries two units for one period. Reading the dividend, added on 2026-11-13
so it could enter the return, raised "SEC period or unit ambiguous" and no evidence was read at all.

Boundary: only this optional per-share figure. Where its tag is ambiguous for a period the dividend is left out,
named in the evidence notes, and nothing is chosen between the two. Ambiguity in any statement figure still stops
the run exactly as before.
"""
import pytest

from tests.test_set2_filed_labels import _evidence, _rows
from tradingagents.dataflows.errors import VendorUnavailableError

REVENUE = {"Revenues": {"units": {"USD": _rows([10, 11, 12])}}}


def _two_currencies(tag):
    return {tag: {"units": {"USD/shares": _rows([0.86, 0.91, 0.91]), "CHF/shares": _rows([0.78, 0.82, 0.82])}}}


def test_a_dividend_declared_in_two_currencies_is_left_out_and_said(monkeypatch, tmp_path):
    package = _evidence(monkeypatch, tmp_path, {**REVENUE, **_two_currencies("CommonStockDividendsPerShareDeclared")})
    assert [f.value for f in package.facts if f.metric == "Revenue" and f.value is not None and f.origin == "reported"] == [10, 11, 12]
    assert not [f for f in package.facts if f.metric == "Dividends Declared Per Share" and f.value is not None]
    assert any("Dividends Declared Per Share ambiguous" in warning and "tag not used" in warning for warning in package.warnings)


def test_an_ambiguous_statement_figure_still_stops_the_run(monkeypatch, tmp_path):
    with pytest.raises(VendorUnavailableError, match="ambiguous for Revenues"):
        _evidence(monkeypatch, tmp_path, {"Revenues": {"units": {"USD": _rows([10, 11, 12]), "EUR": _rows([9, 10, 11])}}})
