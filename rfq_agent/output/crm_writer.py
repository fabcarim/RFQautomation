from __future__ import annotations

import sqlite3
from pathlib import Path

from rfq_agent.models import AggregatedQuoteResult, CRMEntry


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS quotations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ref_number TEXT,
  client_name TEXT,
  date TEXT,
  origin TEXT,
  destination TEXT,
  cargo_type TEXT,
  total_quoted_eur REAL,
  status TEXT DEFAULT 'draft',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


class CRMWriter:
    def __init__(self, db_path: str = "data/quotations.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(SCHEMA_SQL)

    def write(self, result: AggregatedQuoteResult, status: str = "sent") -> CRMEntry:
        entry = CRMEntry(
            ref_number=result.quotation.ref_number,
            client_name=result.rfq_context.client_name,
            date=result.quotation.quotation_date,
            origin=", ".join(result.rfq_context.origins),
            destination=result.rfq_context.final_delivery or result.rfq_context.destination,
            cargo_type=result.rfq_context.cargo_type,
            total_quoted_eur=result.quotation.total_eur,
            status=status,
        )
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO quotations (ref_number, client_name, date, origin, destination, cargo_type, total_quoted_eur, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.ref_number,
                    entry.client_name,
                    entry.date,
                    entry.origin,
                    entry.destination,
                    entry.cargo_type,
                    entry.total_quoted_eur,
                    entry.status,
                ),
            )
        return entry

    def history(self) -> list[dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM quotations ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]
