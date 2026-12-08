import sqlite3
from pathlib import Path

from llm_trace.cli import main


def test_demo_then_report(tmp_path, capsys):
    db = str(tmp_path / "t.db")
    html = str(tmp_path / "r.html")
    assert main(["--db", db, "demo"]) == 0
    assert main(["--db", db, "report", "--html", html]) == 0
    out = capsys.readouterr().out
    assert "mock-small" in out and "TOTAL" in out
    assert Path(html).read_text().startswith("<!doctype html>")
    n = sqlite3.connect(db).execute("SELECT COUNT(*) FROM spans").fetchone()[0]
    assert n == 3 * 24  # demo workload size
