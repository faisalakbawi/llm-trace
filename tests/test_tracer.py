import pytest

from llm_trace import Tracer
from llm_trace.store import Store


def ok_client(prompt, **kw):
    return {"text": "hi " + prompt, "usage": {"prompt_tokens": 10,
                                              "completion_tokens": 5}}


def test_span_recorded(tmp_path):
    store = Store(str(tmp_path / "t.db"))
    tr = Tracer(store, "mock-small")
    resp = tr.call(ok_client, "hello", tags="t1")
    assert resp["text"] == "hi hello"
    row = store.recent(1)[0]
    assert row["model"] == "mock-small"
    assert row["prompt_tokens"] == 10 and row["completion_tokens"] == 5
    assert abs(row["cost_usd"] - (10 * 0.15 + 5 * 0.60) / 1e6) < 1e-12
    assert row["latency_ms"] >= 0 and row["error"] is None


def test_error_span_recorded_and_reraised(tmp_path):
    store = Store(str(tmp_path / "t.db"))
    tr = Tracer(store, "mock-small")

    def bad(prompt, **kw):
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        tr.call(bad, "x")
    row = store.recent(1)[0]
    assert "RuntimeError" in row["error"] and row["cost_usd"] is None


def test_pii_redacted_before_storage(tmp_path):
    store = Store(str(tmp_path / "t.db"))
    tr = Tracer(store, "mock-small", redact_pii=True)
    tr.call(ok_client, "mail sara@example.com")
    assert "sara@example.com" not in store.recent(1)[0]["prompt"]


def test_redaction_off_keeps_text(tmp_path):
    store = Store(str(tmp_path / "t.db"))
    tr = Tracer(store, "mock-small", redact_pii=False)
    tr.call(ok_client, "mail sara@example.com")
    assert "sara@example.com" in store.recent(1)[0]["prompt"]
