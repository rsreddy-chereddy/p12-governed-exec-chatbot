"""Governed tools. Authorization is applied INSIDE each tool (row-level for metrics, document-level for
search), so whatever the LLM asks for, it can only ever see what the user may see."""
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from .authz import Authz

ROOT = Path(__file__).parent.parent


def load_tickets() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.execute("CREATE TABLE tickets (ticket_id, region, product, priority, status, csat REAL, created, "
                "resolved_hours REAL, escalated INT)")
    with open(ROOT / "data" / "tickets.csv") as f:
        rows = [tuple(None if v == "" else v for v in r.values()) for r in csv.DictReader(f)]
    con.executemany("INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?,?)", rows)
    return con


class GovernedTools:
    def __init__(self, authz: Authz, con: sqlite3.Connection | None = None):
        self.authz, self.con = authz, con or load_tickets()
        self.docs = {p.name: p.read_text() for p in (ROOT / "data" / "docs").glob("*.md")}

    def ticket_metrics(self, user: str, region: str | None = None, product: str | None = None) -> dict:
        allowed = self.authz.allowed_regions(user)
        regions = [region] if region else allowed
        regions = [r for r in regions if r in allowed]
        if not regions:
            return {"error": "You don't have access to support data for that region."}
        q = ("SELECT region, COUNT(*), AVG(csat), AVG(resolved_hours), SUM(escalated), "
             "SUM(CASE WHEN status='open' THEN 1 ELSE 0 END) FROM tickets WHERE region IN (%s)"
             % ",".join("?" * len(regions)))
        args = list(regions)
        if product:
            q += " AND product = ?"
            args.append(product)
        rows = self.con.execute(q + " GROUP BY region", args).fetchall()
        return {"regions_included": regions, "rows": [
            {"region": r[0], "tickets": r[1], "avg_csat": round(r[2] or 0, 2), "avg_resolution_hours":
             round(r[3] or 0, 1), "escalations": r[4], "open": r[5]} for r in rows]}

    def search_docs(self, user: str, query: str) -> list[dict]:
        words = set(query.lower().split())
        hits = []
        for name, text in self.docs.items():
            if not self.authz.check(user, "reader", f"document:{name}"):
                continue
            score = len(words & set(text.lower().split()))
            if score:
                hits.append({"doc": name, "text": text, "score": score})
        return sorted(hits, key=lambda h: -h["score"])[:2]
