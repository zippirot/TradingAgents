from types import SimpleNamespace

from tradingagents.graph.trading_graph import TradingAgentsGraph

EVENTS = [
    ((), "tasks", {"id": "1", "name": "Trader", "input": {}, "triggers": []}),
    ((), "tasks", {"id": "1", "name": "Trader", "result": {}, "error": None}),
    ((), "values", {"messages": [], "company_of_interest": "DOCN"}),
]


def run(on_task=None):
    class Graph:
        def stream(self, *_args, **_kwargs):
            yield from EVENTS

    holder = SimpleNamespace(config={}, graph=Graph())
    kwargs = {} if on_task is None else {"on_task": on_task}
    return list(TradingAgentsGraph.stream_run(holder, {"company_of_interest": "DOCN"}, **kwargs))


def test_on_task_receives_start_and_finish_in_order():
    calls = []
    run(lambda *call: calls.append(call))
    assert calls == [("Trader", "start", None), ("Trader", "finish", None)]


def test_yields_are_unchanged_with_and_without_hook():
    assert run(lambda *_: None) == run()


def test_hook_exception_does_not_stop_the_run():
    def boom(*_):
        raise RuntimeError("hook failed")

    assert run(boom) == run()
    assert len(run(boom)) == 1


def finish_calls(chunks):
    events = [(("analyst:1",), "tasks", {"id": "2", "name": "inner", "input": {}, "triggers": []})]
    events += [((), "tasks", chunk) for chunk in chunks]

    class Graph:
        def stream(self, *_args, **_kwargs):
            yield from events

    calls = []
    holder = SimpleNamespace(config={}, graph=Graph())
    list(TradingAgentsGraph.stream_run(holder, {}, on_task=lambda *c: calls.append(c)))
    return calls


def test_failed_task_reports_error_type_from_exception_or_string():
    calls = finish_calls([
        {"id": "1", "name": "A", "error": ValueError("boom (x)"), "result": None},
        {"id": "2", "name": "B", "error": "KeyError('k')", "result": None},
        {"id": "3", "name": "C", "error": KeyError("k")},
    ])
    assert calls == [("A", "finish", "ValueError"), ("B", "finish", "KeyError"), ("C", "finish", "KeyError")]
