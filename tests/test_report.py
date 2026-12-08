from llm_trace.report import percentile, render_html, summary
from llm_trace.store import Span, Store


def make_store(tmp_path):
    store = Store(str(tmp_path / "t.db"))
    for i in range(10):
        store.insert(Span(model="m", prompt="p", response="r",
                          prompt_tokens=10, completion_tokens=10,
                          latency_ms=float(i + 1), cost_usd=0.001))
    return store


def test_percentile_nearest_rank():
    vals = list(range(1, 101))
    assert percentile(vals, 50) == 50
    assert percentile(vals, 95) == 95
    assert percentile([], 95) == 0.0


def test_summary_aggregates(tmp_path):
    store = make_store(tmp_path)
    s = summary(store)
    m = s["models"][0]
    assert m["calls"] == 10
    assert abs(m["cost_usd"] - 0.01) < 1e-12
    assert m["p50_ms"] == 5.0 and m["p95_ms"] == 10.0
    assert s["totals"]["error_rate"] == 0.0


def test_render_html_contains_key_bits(tmp_path):
    store = make_store(tmp_path)
    html = render_html(store)
    assert "<svg" in html and "Recent spans" in html and "m" in html
