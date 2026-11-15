"""A quarterly or annual report SEC's structured-data file has not picked up is read from the filing itself.

NextEra, 2026-11-15: its 10-Qs for June and September 2026 are filed, but SEC's companyfacts file still ends at
March. The app read March as the latest statements, selected the newest 10-Q as the primary filing, and stopped:
"Primary filing at latest statement date unavailable". A run today stopped the same way.

Boundary: only for a 10-Q or 10-K listed in the filer's submissions, filed by the analysis date, whose report date
is later than the newest balance date in companyfacts; at most three of them, newest first. Only the filing's own
undimensioned us-gaap figures are added, with the filing as their source. A filing that cannot be read adds
nothing and the run reads as before. No figure is estimated.
"""
from datetime import date
from decimal import Decimal

from tradingagents.dataflows.filed_instance import InstanceFact
from tradingagents.dataflows.vendors import sec_edgar

CIK = "0000753308"


def _row(start, end, value, filed, form="10-Q"):
    return {**({"start": start} if start else {}), "end": end, "val": value, "filed": filed, "form": form, "accn": "0000753308-26-000031"}


def _gaap():
    return {"Assets": {"units": {"USD": [_row(None, "2026-03-31", 200, "2026-04-23")]}},
            "Revenues": {"units": {"USD": [_row("2026-01-01", "2026-03-31", 67, "2026-04-23")]}}}


def _submissions(*filings):
    return {"cik": 753308, "filings": {"recent": {
        "form": [f[0] for f in filings], "filingDate": [f[1] for f in filings], "reportDate": [f[2] for f in filings],
        "accessionNumber": [f[3] for f in filings], "primaryDocument": ["x.htm"] * len(filings)}}}


def _instance(*facts):
    return {"facts": tuple(InstanceFact(concept=c, value=Decimal(v), unit=u, start=s, end=e, dimensions=d, decimals=-6)
                           for c, v, u, s, e, d in facts),
            "url": "https://www.sec.gov/Archives/edgar/data/753308/000075330826000060/nee-20260630_htm.xml", "content_hash": "ab" * 32}


JUNE = _instance(("us-gaap:Assets", "210", "USD", None, date(2026, 6, 30), ()),
                 ("us-gaap:Revenues", "70", "USD", date(2026, 4, 1), date(2026, 6, 30), ()),
                 ("us-gaap:Revenues", "30", "USD", date(2026, 4, 1), date(2026, 6, 30), (("us-gaap:StatementBusinessSegmentsAxis", "nee:FplMember"),)),
                 ("nee:OwnMeasure", "5", "USD", None, date(2026, 6, 30), ()))


def _evidence(monkeypatch, tmp_path, submissions, read, as_of="2026-08-03"):
    asked = []

    def filed(cik, accession):
        asked.append(accession)
        return read(accession)

    monkeypatch.setattr(sec_edgar, "cik_for", lambda ticker: CIK)
    monkeypatch.setattr(sec_edgar, "get_config", lambda: {"data_cache_dir": str(tmp_path)})
    monkeypatch.setattr(sec_edgar, "_cached_json", lambda url, name: submissions if "submissions" in url else {"cik": 753308, "facts": {"us-gaap": _gaap()}})
    monkeypatch.setattr(sec_edgar, "_filing_statement_data", filed)
    return sec_edgar.get_financial_evidence("NEE", as_of), asked


FILINGS = (("10-Q", "2026-07-24", "2026-06-30", "0000753308-26-000060"), ("10-Q", "2026-04-23", "2026-03-31", "0000753308-26-000031"),
           ("8-K", "2026-07-24", "2026-07-24", "0000753308-26-000058"))


def test_a_later_report_missing_from_the_structured_file_is_read_from_the_filing(monkeypatch, tmp_path):
    package, asked = _evidence(monkeypatch, tmp_path, _submissions(*FILINGS), lambda accession: JUNE)
    assert asked == ["0000753308-26-000060"]                                     # only the report the file lacks
    assets = max((f for f in package.facts if f.metric == "Total Assets" and f.value is not None), key=lambda f: f.period_end)
    assert (str(assets.period_end), assets.value) == ("2026-06-30", 210)
    source = next(s for s in package.sources if s.source_id in assets.source_ids)
    assert source.url.endswith("nee-20260630_htm.xml") and source.accession == "0000753308-26-000060" and str(source.filed_date) == "2026-07-24"
    revenue = [f for f in package.facts if f.metric == "Revenue" and str(f.period_end) == "2026-06-30" and f.origin == "reported"]
    assert [f.value for f in revenue] == [70]                                     # the segment figure is not a company total
    assert any("read from the filing itself" in warning for warning in package.warnings)


def test_nothing_is_read_when_the_structured_file_is_current_or_the_report_is_after_the_date(monkeypatch, tmp_path):
    package, asked = _evidence(monkeypatch, tmp_path, _submissions(*FILINGS[1:]), lambda accession: JUNE)
    assert asked == [] and not any("filing itself" in w for w in package.warnings)
    package, asked = _evidence(monkeypatch, tmp_path, _submissions(*FILINGS), lambda accession: JUNE, as_of="2026-07-01")
    assert asked == []


def test_a_filing_that_cannot_be_read_leaves_the_run_as_it_was(monkeypatch, tmp_path):
    from tradingagents.dataflows.errors import VendorUnavailableError

    def broken(accession):
        raise VendorUnavailableError("SEC filing index unreadable")

    package, asked = _evidence(monkeypatch, tmp_path, _submissions(*FILINGS), broken)
    assert asked == ["0000753308-26-000060"]
    assert max(str(f.period_end) for f in package.facts if f.metric == "Total Assets" and f.value is not None) == "2026-03-31"
    assert any("could not be read" in warning for warning in package.warnings)


def test_an_unreadable_filing_list_changes_nothing(monkeypatch, tmp_path):
    package, asked = _evidence(monkeypatch, tmp_path, {"cik": 753308}, lambda accession: JUNE)
    assert asked == [] and max(str(f.period_end) for f in package.facts if f.metric == "Total Assets" and f.value is not None) == "2026-03-31"


def test_a_filing_that_states_one_figure_two_ways_is_not_read(monkeypatch, tmp_path):
    """Prologis, 2026-11-15: its 10-Q covers two registrants (the company and its operating partnership), each
    with its own undimensioned figures. Reading both made cash at one date two values and no evidence was read at
    all. Such a filing adds nothing and is named; the run reads as it did before."""
    two = _instance(("us-gaap:Assets", "210", "USD", None, date(2026, 6, 30), ()),
                    ("us-gaap:CashAndCashEquivalentsAtCarryingValue", "11", "USD", None, date(2026, 6, 30), ()),
                    ("us-gaap:CashAndCashEquivalentsAtCarryingValue", "12", "USD", None, date(2026, 6, 30), ()))
    package, _ = _evidence(monkeypatch, tmp_path, _submissions(*FILINGS), lambda accession: two)
    assert max(str(f.period_end) for f in package.facts if f.metric == "Total Assets" and f.value is not None) == "2026-03-31"
    assert any("states the same figure more than one way" in warning for warning in package.warnings)
