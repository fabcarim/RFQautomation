from __future__ import annotations

from rfq_agent.agents.base import BaseAgent
from rfq_agent.models import RFQContext, TariffLeg, TariffResearchResult
from rfq_agent.utils.prompt_library import TARIFF_RESEARCH_PROMPT


class TariffResearchAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(TARIFF_RESEARCH_PROMPT)

    def run(self, rfq_context: RFQContext) -> TariffResearchResult:
        data = self.invoke(self.serialize(rfq_context.to_dict()))
        legs = [TariffLeg(**leg) for leg in data["legs"]]
        return TariffResearchResult(legs=legs, notes=data.get("notes", []))

    def mock_response(self, payload: dict) -> dict:
        destination = payload["destination"]
        origin = payload["origins"][0]
        road_destination = payload.get("final_delivery") or destination
        return {
            "legs": [
                {
                    "origin": origin,
                    "destination": destination,
                    "mode": "sea",
                    "rate_min": 95000,
                    "rate_max": 120000,
                    "currency": "EUR",
                    "validity_window": "15 days",
                    "surcharges": ["BAF", "THC origin", "THC destination", "heavy-lift crane premium"],
                    "restrictions": ["Confirm berth/crane availability for heavy project cargo."],
                },
                {
                    "origin": destination,
                    "destination": road_destination,
                    "mode": "road",
                    "rate_min": 18000,
                    "rate_max": 24000,
                    "currency": "EUR",
                    "validity_window": "15 days",
                    "surcharges": ["permits", "escort if required"],
                    "restrictions": ["Final axle-load survey required before dispatch."],
                },
            ],
            "notes": ["Indicative project cargo pricing generated from offline fallback heuristics."],
        }
