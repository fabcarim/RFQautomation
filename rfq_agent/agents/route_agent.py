from __future__ import annotations

from rfq_agent.agents.base import BaseAgent
from rfq_agent.models import RFQContext, RouteLeg, RoutePlanResult
from rfq_agent.utils.prompt_library import ROUTE_PLANNING_PROMPT


class RoutePlanningAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(ROUTE_PLANNING_PROMPT)

    def run(self, rfq_context: RFQContext) -> RoutePlanResult:
        data = self.invoke(self.serialize(rfq_context.to_dict()))
        route = [RouteLeg(**leg) for leg in data["recommended_route"]]
        return RoutePlanResult(
            recommended_route=route,
            total_transit_time=data["total_transit_time"],
            mode_recommendation=data["mode_recommendation"],
            notes=data.get("notes", []),
        )

    def mock_response(self, payload: dict) -> dict:
        origin = payload["origins"][0]
        destination = payload["destination"]
        final_delivery = payload.get("final_delivery") or destination
        return {
            "recommended_route": [
                {
                    "origin": origin,
                    "destination": destination,
                    "mode": "sea",
                    "transit_time_days": "4-6",
                    "rationale": "Short-sea breakbulk option with direct Adriatic/Eastern Mediterranean coverage.",
                },
                {
                    "origin": destination,
                    "destination": final_delivery,
                    "mode": "road",
                    "transit_time_days": "1-2",
                    "rationale": "Final inland delivery via heavy-haul road move after port discharge.",
                },
            ],
            "total_transit_time": "6-8 days excluding port handling",
            "mode_recommendation": "Sea + road multimodal solution optimized for heavy project cargo.",
            "notes": ["Validate road permits and unloading window at consignee site."],
        }
