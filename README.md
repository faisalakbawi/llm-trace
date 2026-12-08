# llm-trace

Zero-dependency (stdlib-only) tracing for LLM calls: wrap any client
callable, record every call as a span in SQLite (prompt, response, tokens,
latency, cost, error), then get per-model aggregates and a self-contained
HTML report.

```
pip install -r requirements.txt   # just pytest, for the tests
export PYTHONPATH=src

python -m llm_trace.cli demo      # scripted mock workload -> results/traces.db
python -m llm_trace.cli report    # table + results/report.html
pytest -q
python eval/validate.py           # independent recompute of report numbers (CI gate)
```

## Client contract

Any callable that takes a prompt and returns a dict:

```python
{"text": str, "usage": {"prompt_tokens": int, "completion_tokens": int}}
```

```python
from llm_trace import Tracer
from llm_trace.store import Store

tracer = Tracer(Store("traces.db"), model="gpt-4o-mini")
resp = tracer.call(my_client, "Summarize this ticket ...", tags="support")
```

Failed calls are recorded too (error + latency, no cost) and then re-raised.

## What the demo shows

`demo/mock_llm.py` is a deterministic mock (seeded RNG, scripted token
counts, one scripted failure every 13th large-model call). It does a small
amount of real CPU work per call so latencies are real wall-clock
measurements of the wrapper around the mock - not of any API.

Typical run (72 calls; tokens and cost are deterministic, latencies vary
by machine):

| model | calls | tokens | cost | p50 | p95 | errors |
|---|---|---|---|---|---|---|
| mock-large | 24 | 5,129 | $0.0582 | ~7.5 ms | ~9.3 ms | 1 |
| mock-mid | 24 | 3,410 | $0.0117 | ~3.1 ms | ~3.8 ms | 0 |
| mock-small | 24 | 1,929 | $0.0007 | ~1.0 ms | ~1.2 ms | 0 |
| **total** | 72 | 10,468 | $0.0707 | | | 1 (1.4%) |

## Design

- **Redaction before storage.** Email, IBAN, card and phone patterns are
  replaced with `[KIND-REDACTED]` before a span hits the database
  (disable with `Tracer(..., redact_pii=False)`). Pattern order matters:
  a spaced IBAN tail looks like a card number, so IBAN runs first
  (there is a regression test for this).
- **Cost is computed, not trusted.** `pricing.py` holds per-model USD per
  1M tokens; the span cost is input/output tokens x price. `eval/validate.py`
  recomputes every model's total cost straight from SQLite with separate
  SQL and fails CI if it disagrees with the report path.
- **Error spans are first-class.** A raised client still produces a span
  (with the exception text) so error rate and retry-storm debugging work.

## Verification

- 16 pytest tests: pricing math, redaction patterns (incl. false-positive
  checks), span recording for success/failure, redaction on/off,
  percentile nearest-rank, aggregation, CLI end-to-end.
- `eval/validate.py` (CI gate): independent cost recomputation per model,
  sane totals, scripted errors present, and no raw email/card strings
  survive in any stored prompt or response.

## Limitations

- The pricing table is illustrative and will go stale - verify vendor
  prices before using the numbers for budgeting.
- Demo-scale: one writer, no batching, no sampling, no retention policy.
  A production tracer wants an async queue and a real backend.
- Percentiles on tens of spans are illustrative, not SLOs.
- The HTML report is intentionally plain (inline SVG, no JS).

Built with AI assistance.
