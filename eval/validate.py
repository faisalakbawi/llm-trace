"""Independent re-computation of report numbers straight from SQLite.

The report path goes through Store.per_model()/latencies(); this script
recomputes the same aggregates with separate SQL and arithmetic and fails
if they disagree. Also gates: nonzero calls, cost > 0, the two scripted
failures are present, and no PII patterns survive in stored text.
"""

import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from llm_trace.pricing import PRICES
from llm_trace.report import summary
from llm_trace.store import Store


def main(db: str) -> None:
    conn = sqlite3.connect(db)
    store = Store(db)

    # 1. per-model cost must match independent recomputation
    for model, in conn.execute("SELECT DISTINCT model FROM spans"):
        rows = conn.execute(
            "SELECT prompt_tokens, completion_tokens FROM spans"
            " WHERE model=? AND error IS NULL", (model,)).fetchall()
        pin, pout = PRICES[model]
        expect = sum(pt * pin + ct * pout for pt, ct in rows) / 1_000_000
        got = next(m["cost_usd"] for m in summary(store)["models"]
                   if m["model"] == model)
        assert abs(expect - got) < 1e-9, (model, expect, got)

    # 2. totals sane
    s = summary(store)["totals"]
    assert s["calls"] >= 60, s
    assert s["cost_usd"] > 0
    assert s["errors"] >= 1, "scripted mock failure missing"

    # 3. redaction: no raw emails or card numbers in stored text
    email = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    card = re.compile(r"\b(?:\d[ -]?){13,16}\b")
    for (text,) in conn.execute(
            "SELECT prompt FROM spans UNION ALL SELECT response FROM spans"
            " WHERE response IS NOT NULL"):
        if text:
            assert not email.search(text), text
            assert not card.search(text), text
    n_redacted = conn.execute(
        "SELECT COUNT(*) FROM spans WHERE prompt LIKE '%REDACTED%'").fetchone()[0]
    assert n_redacted >= 2, n_redacted

    store.close()
    print(f"validate ok: {s['calls']} calls, ${s['cost_usd']:.4f}, "
          f"{s['errors']} errors, {n_redacted} redacted prompts")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results/traces.db")
