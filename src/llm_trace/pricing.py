"""Per-model pricing and cost math.

Prices are USD per 1M tokens (input, output). The table below is
ILLUSTRATIVE - vendor prices change; verify before using for budgeting.
"""

PRICES = {
    # demo/mock models used by the demo script
    "mock-small": (0.15, 0.60),
    "mock-mid": (1.25, 5.00),
    "mock-large": (5.00, 15.00),
    # real-world reference points (illustrative, verify current prices)
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "claude-haiku": (0.80, 4.00),
}


def cost_usd(model: str, prompt_tokens: int, completion_tokens: int,
             prices: dict | None = None) -> float:
    table = PRICES if prices is None else prices
    if model not in table:
        raise KeyError(f"no price for model {model!r}; pass prices= to add one")
    pin, pout = table[model]
    return (prompt_tokens * pin + completion_tokens * pout) / 1_000_000
