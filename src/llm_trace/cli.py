"""CLI: llm-trace demo | report."""

import argparse
import sys
from pathlib import Path

from .report import render_html, summary
from .store import Store


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="llm-trace")
    ap.add_argument("--db", default="results/traces.db")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="run scripted mock LLM calls into the db")
    rp = sub.add_parser("report", help="print summary and write HTML report")
    rp.add_argument("--html", default="results/report.html")
    args = ap.parse_args(argv)

    if args.cmd == "demo":
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "demo"))
        from mock_llm import run_demo
        run_demo(args.db)
        print(f"demo spans written to {args.db}")
        return 0

    store = Store(args.db)
    s = summary(store)
    print(f"{'model':<12} {'calls':>5} {'tokens':>8} {'cost':>10} "
          f"{'p50ms':>7} {'p95ms':>7} {'errors':>6}")
    for m in s["models"]:
        print(f"{m['model']:<12} {m['calls']:>5} "
              f"{m['prompt_tokens'] + m['completion_tokens']:>8} "
              f"${m['cost_usd']:>9.4f} {m['p50_ms']:>7.1f} {m['p95_ms']:>7.1f} "
              f"{m['errors']:>6}")
    t = s["totals"]
    print(f"TOTAL calls={t['calls']} cost=${t['cost_usd']:.4f} "
          f"errors={t['errors']} ({t['error_rate']:.1%})")
    Path(args.html).parent.mkdir(parents=True, exist_ok=True)
    Path(args.html).write_text(render_html(store))
    store.close()
    print(f"wrote {args.html}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
