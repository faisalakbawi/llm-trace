"""Tracer: wraps an LLM client callable, records spans.

Client contract: fn(prompt: str, **kw) -> dict with keys
  text: str
  usage: {"prompt_tokens": int, "completion_tokens": int}
Raise to signal a failed call; the span is still recorded with the error.
"""

import time

from .pricing import cost_usd
from .redact import redact
from .store import Span, Store


class Tracer:
    def __init__(self, store: Store, model: str, redact_pii: bool = True,
                 prices: dict | None = None):
        self.store = store
        self.model = model
        self.redact_pii = redact_pii
        self.prices = prices

    def _clean(self, text: str | None) -> str | None:
        if text is None or not self.redact_pii:
            return text
        return redact(text)

    def call(self, fn, prompt: str, tags: str | None = None, **kw) -> dict:
        t0 = time.perf_counter()
        error = None
        resp = None
        try:
            resp = fn(prompt, **kw)
            return resp
        except Exception as e:  # span still recorded, then re-raise
            error = f"{type(e).__name__}: {e}"
            raise
        finally:
            latency_ms = (time.perf_counter() - t0) * 1000
            usage = (resp or {}).get("usage") or {}
            pt, ct = usage.get("prompt_tokens"), usage.get("completion_tokens")
            cost = None
            if error is None and pt is not None and ct is not None:
                cost = cost_usd(self.model, pt, ct, self.prices)
            self.store.insert(Span(
                model=self.model,
                prompt=self._clean(prompt) or "",
                response=self._clean((resp or {}).get("text")),
                prompt_tokens=pt, completion_tokens=ct,
                latency_ms=latency_ms, cost_usd=cost,
                error=error, tags=tags))
