from __future__ import annotations

from rfq_agent.agents.base import BaseAgent
from rfq_agent.models import ComplianceResult, RFQContext
from rfq_agent.utils.prompt_library import COMPLIANCE_PROMPT


class ComplianceAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(COMPLIANCE_PROMPT)

    def run(self, rfq_context: RFQContext) -> ComplianceResult:
        data = self.invoke(self.serialize(rfq_context.to_dict()))
        return ComplianceResult(
            likely_hs_codes=data["likely_hs_codes"],
            documentation_checklist=data["documentation_checklist"],
            restrictions=data["restrictions"],
            notes=data.get("notes", []),
        )

    def mock_response(self, payload: dict) -> dict:
        return {
            "likely_hs_codes": [payload.get("hs_code_hint") or "7308.90"],
            "documentation_checklist": [
                "Commercial invoice",
                "Packing list",
                "Bill of lading",
                "Export customs filing",
                "Import clearance instructions for Greece",
            ],
            "restrictions": ["No material restrictions identified for steel structures, subject to standard customs review."],
            "notes": ["Verify consignee VAT/import setup for DAP delivery."],
        }
