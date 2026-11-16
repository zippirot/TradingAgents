"""The Fundamentals Analyst is asked to measure its forecast and multiple from the newest filed months too."""
import inspect

from tradingagents.agents.analysts import fundamentals_analyst


def test_the_analyst_is_asked_to_use_the_months_filed_since_the_last_year():
    text = inspect.getsource(fundamentals_analyst)
    assert "the months filed since that year and the last four filed quarters" in text
    assert "measuring it from the newest filed months as well as the last filed year when the two differ" in text
    assert "on the last four filed quarters where that is given as well as on the last filed year" in text
