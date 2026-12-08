"""SQLite span storage and aggregate queries. Stdlib only."""

import sqlite3
import time
from dataclasses import dataclass, asdict

SCHEMA = """
CREATE TABLE IF NOT EXISTS spans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    model TEXT NOT NULL,
    prompt TEXT NOT NULL,
    response TEXT,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    latency_ms REAL NOT NULL,
    cost_usd REAL,
    error TEXT,
    tags TEXT
);
CREATE INDEX IF NOT EXISTS idx_spans_model ON spans(model);
"""


@dataclass
class Span:
    model: str
    prompt: str
    response: str | None
    prompt_tokens: int | None
    completion_tokens: int | None
    latency_ms: float
    cost_usd: float | None
    error: str | None = None
    tags: str | None = None
    ts: float = 0.0

    def __post_init__(self):
        if not self.ts:
            self.ts = time.time()


class Store:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path)
        self.conn.executescript(SCHEMA)

    def insert(self, span: Span) -> int:
        cur = self.conn.execute(
            "INSERT INTO spans (ts, model, prompt, response, prompt_tokens,"
            " completion_tokens, latency_ms, cost_usd, error, tags)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (span.ts, span.model, span.prompt, span.response,
             span.prompt_tokens, span.completion_tokens, span.latency_ms,
             span.cost_usd, span.error, span.tags))
        self.conn.commit()
        return cur.lastrowid

    def per_model(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT model, COUNT(*) AS calls,"
            " COALESCE(SUM(prompt_tokens),0), COALESCE(SUM(completion_tokens),0),"
            " COALESCE(SUM(cost_usd),0),"
            " SUM(CASE WHEN error IS NOT NULL THEN 1 ELSE 0 END)"
            " FROM spans GROUP BY model ORDER BY model").fetchall()
        return [dict(zip(("model", "calls", "prompt_tokens",
                          "completion_tokens", "cost_usd", "errors"), r))
                for r in rows]

    def latencies(self, model: str | None = None) -> list[float]:
        if model:
            rows = self.conn.execute(
                "SELECT latency_ms FROM spans WHERE model=? ORDER BY latency_ms",
                (model,)).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT latency_ms FROM spans ORDER BY latency_ms").fetchall()
        return [r[0] for r in rows]

    def recent(self, limit: int = 20) -> list[dict]:
        rows = self.conn.execute(
            "SELECT ts, model, prompt, response, prompt_tokens,"
            " completion_tokens, latency_ms, cost_usd, error"
            " FROM spans ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        cols = ("ts", "model", "prompt", "response", "prompt_tokens",
                "completion_tokens", "latency_ms", "cost_usd", "error")
        return [dict(zip(cols, r)) for r in rows]

    def close(self):
        self.conn.close()
