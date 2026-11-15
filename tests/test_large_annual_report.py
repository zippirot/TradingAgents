"""A very large annual report is still read.

Duke Energy, 2026-11-15 (third list, all four dates): its combined 10-K for eight registrants is 16,080,280 bytes
and the reader stopped at 16,000,000 ("SEC document byte limit exceeded"), so the run had no annual report.

Boundary: the ceiling on one filed document rises to 24 MB. It stays a ceiling: a larger file is still refused.
"""
from tradingagents.dataflows.vendors import sec_documents

DUKE_10K_BYTES = 16_080_280


def test_the_ceiling_admits_the_largest_report_seen_and_remains_a_ceiling():
    assert DUKE_10K_BYTES < sec_documents._DOCUMENT_TRANSPORT_MAX_BYTES <= 24_000_000
