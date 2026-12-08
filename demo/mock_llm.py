"""Deterministic mock LLM client + scripted demo workload.

The mock does a small amount of real CPU work per call so measured
latencies are real wall-clock measurements (of the mock, not of any API).
Deterministic: seeded RNG, fixed prompt list, scripted token counts and
two scripted failures. No network, no keys.
"""

import hashlib
import random

PROMPTS = [
    "Summarize the refund policy in one sentence.",
    "Translate 'good morning' to Arabic.",
    "Is this review positive or negative: 'loved it'?",
    "Extract the total from: invoice total EUR 42.50.",
    "Reply to the customer asking about order 1042.",
    "Classify this ticket: billing, bug, or feature.",
    "My email is sara@example.com, can you confirm it?",   # PII: redacted
    "Card on file is 4111 1111 1111 1111, verify.",        # PII: redacted
]

MODELS = {
    # model: (avg work iterations, tokens-in range, tokens-out range, fail every N)
    "mock-small": (2000, (20, 60), (15, 80), 0),
    "mock-mid": (8000, (30, 90), (40, 160), 0),
    "mock-large": (20000, (40, 120), (60, 240), 13),  # every 13th large call fails
}


class MockLLM:
    def __init__(self, model: str, seed: int = 42):
        self.model = model
        self.rng = random.Random(seed)
        self.n = 0

    def __call__(self, prompt: str, **kw) -> dict:
        self.n += 1
        work, tin, tout, fail_every = MODELS[self.model]
        if fail_every and self.n % fail_every == 0:
            raise RuntimeError("mock upstream 500")
        # real, tiny CPU work so latency_ms is measured, not scripted
        h = hashlib.sha256(prompt.encode()).digest()
        for _ in range(work + self.rng.randint(0, work // 2)):
            h = hashlib.sha256(h).digest()
        pt = self.rng.randint(*tin)
        ct = self.rng.randint(*tout)
        return {
            "text": f"[{self.model}] response to: {prompt[:48]} (digest {h.hex()[:6]})",
            "usage": {"prompt_tokens": pt, "completion_tokens": ct},
        }


def run_demo(db_path: str, calls_per_model: int = 24) -> dict:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
    from llm_trace import Tracer
    from llm_trace.store import Store

    store = Store(db_path)
    errors = 0
    for model in MODELS:
        client = MockLLM(model)
        tracer = Tracer(store, model)
        for i in range(calls_per_model):
            prompt = PROMPTS[i % len(PROMPTS)]
            try:
                tracer.call(client, prompt, tags="demo")
            except RuntimeError:
                errors += 1
    store.close()
    return {"errors": errors}
