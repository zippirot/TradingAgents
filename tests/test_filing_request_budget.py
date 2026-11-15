"""A first run of a company is not stopped by the reader's own request budget.

Target, 2026-11-15 (third list, 2026-05-01, the first run of the company): three results reports whose exhibits
are found through the filing index need the metadata, two statements, and for each report its cover, its index and
its exhibit: twelve requests. The budget was ten, the last exhibit was refused, and the run stopped with "earnings
exhibit unavailable". The same run passed once the earlier pages were cached.

Boundary: the budget for the filing package rises to cover that shape with room for a fourth exhibit; it stays a
budget, and the time limit rises in step. Nothing else about selection changes.
"""
from tradingagents.dataflows.vendors import sec_documents

NEEDED = 1 + 2 + 3 * 3          # metadata, the 10-K and 10-Q, and cover + index + exhibit for three results reports


def test_the_budget_covers_three_results_reports_found_through_their_index():
    assert NEEDED < sec_documents._FILING_REQUEST_BUDGET <= 20
    assert sec_documents._FILING_SECONDS_BUDGET >= 9 * sec_documents._FILING_REQUEST_BUDGET
