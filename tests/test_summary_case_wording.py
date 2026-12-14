"""The executive summary says a case's arithmetic was checked, not that the case was validated.

Found 2026-12-13 (ledger): 6 of 12 scored reports were marked down because the code-written summary sentence
called the adopted case "validated" while the same report says its forecast and multiple are assumptions and
"this is not validated fair value". Only the arithmetic and source figures are checked.

Boundary: wording of the adopted-case and no-adoption sentences only, in every summary language.
"""
from tradingagents import report_summary as rs

OLD = ("validated", "validado", "validé", "geprüftes Szenario", "经过验证", "検証済み", "검증된", "सत्यापित", "اجتاز التحقق", "проверенный сценарий")


def test_the_adopted_case_sentence_claims_only_an_arithmetic_check_in_every_language():
    assert "a case {author} whose arithmetic was checked" in rs._ADOPTED_CASE["English"]
    assert len(rs._ADOPTED_CASE) == 11
    for language, sentence in rs._ADOPTED_CASE.items():
        assert not any(word in sentence for word in OLD), language
        assert "{quality}" in sentence and "{author}" in sentence, language


def test_the_no_adoption_sentence_does_not_speak_of_a_validated_case():
    assert "validated" not in rs._NO_ADOPTION["English"]
    assert "no adopted case" in rs._NO_ADOPTION["English"]
