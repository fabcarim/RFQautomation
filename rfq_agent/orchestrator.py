from __future__ import annotations

import os
import sqlite3
from datetime import UTC, datetime

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    def load_dotenv():
        return False

from rfq_agent.aggregator import Aggregator
from rfq_agent.agents.compliance_agent import ComplianceAgent
from rfq_agent.agents.quote_composer import QuoteComposerAgent
from rfq_agent.agents.route_agent import RoutePlanningAgent
from rfq_agent.agents.tariff_agent import TariffResearchAgent
from rfq_agent.models import AggregatedQuoteResult, RFQContext
from rfq_agent.output.crm_writer import CRMWriter

load_dotenv()


class RFQOrchestrator:
    def __init__(self, db_path: str = "data/quotations.db") -> None:
        self.tariff_agent = TariffResearchAgent()
        self.route_agent = RoutePlanningAgent()
        self.compliance_agent = ComplianceAgent()
        self.quote_composer = QuoteComposerAgent()
        self.aggregator = Aggregator()
        self.crm_writer = CRMWriter(db_path=db_path)
        self.default_margin = float(os.getenv("DEFAULT_MARGIN", "0.15"))

    def process(self, rfq_context: RFQContext) -> AggregatedQuoteResult:
        tariff = self.tariff_agent.run(rfq_context)
        route = self.route_agent.run(rfq_context)
        compliance = self.compliance_agent.run(rfq_context)
        ref_number = self._next_ref_number()
        payload = {
            "rfq_context": rfq_context.to_dict(),
            "tariff": self.tariff_agent.serialize(tariff),
            "route": self.route_agent.serialize(route),
            "compliance": self.compliance_agent.serialize(compliance),
            "margin": self.default_margin,
        }
        quotation, quote_notes = self.quote_composer.run(payload, ref_number=ref_number, client_name=rfq_context.client_name)
        return self.aggregator.aggregate(rfq_context, tariff, route, compliance, quotation, quote_notes)

    def save_to_crm(self, result: AggregatedQuoteResult, status: str = "sent"):
        return self.crm_writer.write(result, status=status)

    def crm_history(self) -> list[dict]:
        return self.crm_writer.history()

    def _next_ref_number(self) -> str:
        with sqlite3.connect(self.crm_writer.db_path) as conn:
            row = conn.execute("SELECT COUNT(*) FROM quotations").fetchone()
        sequence = (row[0] if row else 0) + 1
        return f"SCS-{datetime.now(UTC):%Y}-{sequence:04d}"
