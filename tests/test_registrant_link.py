"""A company that reorganised under a new registrant is read from the registrant it was on the analysis date.

Exxon, 2026-11-14: on 2026-07-01 the ticker XOM passed to a new holding company (Form 8-K12B). Its first
statements were filed 2026-08-03; everything earlier sits under the old registrant, which has no ticker. Every
past-date run stopped with "no statement evidence filed by" the date.

Boundary: a hand-kept table, one row. Before the change date the old registrant is the company, and only when
the new registrant's filings repeat the old one's year-end total assets and equity exactly. Otherwise, and for
every company with no row, nothing changes. Dates on or after the change still read the new registrant alone.
"""
import pytest

from tradingagents.dataflows.vendors import sec_edgar

NEW, OLD = "0002115436", "0000034088"


def _facts(assets, equity, filed, form="10-K"):
    def rows(value):
        return {"units": {"USD": [{"end": "2025-12-31", "val": value, "filed": filed, "form": form}]}}
    return {"facts": {"us-gaap": {"Assets": rows(assets), "StockholdersEquity": rows(equity)}}}


@pytest.fixture
def filed(monkeypatch):
    books = {OLD: _facts(448980000000, 259386000000, "2026-02-18"),
             NEW: _facts(448980000000, 259386000000, "2026-08-03", "10-Q")}
    monkeypatch.setattr(sec_edgar, "_cached_json", lambda url, name: books[name[3:13]])
    return books


def test_before_the_change_the_old_registrant_is_the_company(filed):
    assert sec_edgar.as_registered(NEW, "2026-06-01") == OLD
    assert sec_edgar.as_registered(NEW, "2026-06-30") == OLD


def test_on_or_after_the_change_and_for_any_other_company_nothing_changes(filed):
    assert sec_edgar.as_registered(NEW, "2026-07-01") == NEW
    assert sec_edgar.as_registered(NEW, "2026-11-14") == NEW
    assert sec_edgar.as_registered("0000320193", "2026-06-01") == "0000320193"
    assert sec_edgar.as_registered(None, "2026-06-01") is None
    assert sec_edgar.as_registered(OLD, "2026-06-01") == OLD


def test_the_link_is_refused_when_the_year_end_figures_do_not_agree(filed):
    filed[NEW] = _facts(448980000001, 259386000000, "2026-08-03", "10-Q")
    assert sec_edgar.as_registered(NEW, "2026-06-01") == NEW
    filed[NEW] = {"facts": {"us-gaap": {}}}                       # the new registrant repeats no year-end figure
    assert sec_edgar.as_registered(NEW, "2026-06-01") == NEW


def test_the_table_names_its_source_for_every_row():
    for link in sec_edgar.registrant_links():
        assert link["source"] and link["effective"] and link["successor"] != link["predecessor"]
        assert len(link["successor"]) == len(link["predecessor"]) == 10


def test_the_evidence_says_which_registrant_filed_it(filed, monkeypatch, tmp_path):
    monkeypatch.setattr(sec_edgar, "cik_for", lambda ticker: NEW)
    monkeypatch.setattr(sec_edgar, "get_config", lambda: {"data_cache_dir": str(tmp_path)})
    filed[OLD] = {"cik": 34088, **filed[OLD]}
    package = sec_edgar.get_financial_evidence("XOM", "2026-06-01")
    assert package.cik == OLD
    assert any("predecessor registrant" in warning and "8-K12B" in warning for warning in package.warnings)
