from __future__ import annotations

from datetime import date, timedelta

from rfq_agent.agents.base import BaseAgent
from rfq_agent.models import QuoteLineItem, Quotation
from rfq_agent.utils.prompt_library import QUOTE_COMPOSER_PROMPT


class QuoteComposerAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(QUOTE_COMPOSER_PROMPT)

    def run(self, payload: dict, ref_number: str, client_name: str) -> tuple[Quotation, list[str]]:
        data = self.invoke(payload)
        today = date.today()
        validity_date = today + timedelta(days=int(data.get("validity_days", 15)))
        quotation = Quotation(
            ref_number=ref_number,
            client_name=client_name,
            quotation_date=today.isoformat(),
            validity_date=validity_date.isoformat(),
            cargo_summary=data["cargo_summary"],
            hs_code=data.get("hs_code"),
            transport_breakdown=[QuoteLineItem(**item) for item in data["transport_breakdown"]],
            port_handling_charges=[QuoteLineItem(**item) for item in data["port_handling_charges"]],
            surcharges=[QuoteLineItem(**item) for item in data["surcharges"]],
            optional_services=[QuoteLineItem(**item) for item in data["optional_services"]],
            total_eur=sum(item["amount"] for bucket in [
                data["transport_breakdown"], data["port_handling_charges"], data["surcharges"], data["optional_services"]
            ] for item in bucket),
            exchange_rate_note=data["exchange_rate_note"],
            inclusions=data["inclusions"],
            exclusions=data["exclusions"],
            payment_terms=data["payment_terms"],
        )
        return quotation, data.get("notes", [])

    def mock_response(self, payload: dict) -> dict:
        margin = float(payload.get("margin", 0.15))
        tariff = payload["tariff"]
        sea_leg = tariff["legs"][0]
        road_leg = tariff["legs"][1]
        def priced(mid):
            return round(mid * (1 + margin), 2)
        sea_amount = priced((sea_leg["rate_min"] + sea_leg["rate_max"]) / 2)
        road_amount = priced((road_leg["rate_min"] + road_leg["rate_max"]) / 2)
        return {
            "cargo_summary": payload["rfq_context"]["cargo_items"][0]["description"],
            "hs_code": payload["compliance"]["likely_hs_codes"][0],
            "transport_breakdown": [
                {"category": "transport", "description": f"Sea freight {sea_leg['origin']} → {sea_leg['destination']}", "amount": sea_amount, "currency": "EUR"},
                {"category": "transport", "description": f"Road delivery {road_leg['origin']} → {road_leg['destination']}", "amount": road_amount, "currency": "EUR"},
            ],
            "port_handling_charges": [
                {"category": "port", "description": "Loading, discharge, and port coordination", "amount": 17250.0, "currency": "EUR"}
            ],
            "surcharges": [
                {"category": "surcharge", "description": "Fuel and heavy-lift operational surcharge", "amount": 9750.0, "currency": "EUR"}
            ],
            "optional_services": [
                {"category": "optional", "description": "Customs coordination and document management", "amount": 3250.0, "currency": "EUR"}
            ],
            "exchange_rate_note": "All amounts quoted in EUR.",
            "inclusions": ["Main carriage", "Port handling", "Final inland delivery coordination"],
            "exclusions": ["Cargo insurance unless requested", "Storage beyond free time", "Unforeseen tax or duty changes"],
            "payment_terms": "Payment within 30 days from invoice date.",
            "validity_days": 15,
            "notes": ["Offline quotation composed using deterministic fallback logic."],
        }
