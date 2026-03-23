from __future__ import annotations

from rfq_agent.models import AggregatedQuoteResult, ComplianceResult, Quotation, RFQContext, RoutePlanResult, TariffResearchResult


class Aggregator:
    def aggregate(
        self,
        rfq_context: RFQContext,
        tariff: TariffResearchResult,
        route: RoutePlanResult,
        compliance: ComplianceResult,
        quotation: Quotation,
        quote_notes: list[str] | None = None,
    ) -> AggregatedQuoteResult:
        warnings: list[str] = []
        route_pairs = {(leg.origin, leg.destination, leg.mode) for leg in route.recommended_route}
        for tariff_leg in tariff.legs:
            if (tariff_leg.origin, tariff_leg.destination, tariff_leg.mode) not in route_pairs:
                warnings.append(
                    f"Tariff leg {tariff_leg.origin} -> {tariff_leg.destination} ({tariff_leg.mode}) not found in route plan."
                )
        if any("blocked" in restriction.lower() for restriction in compliance.restrictions):
            warnings.append("Compliance output indicates a blocking restriction that requires re-review.")
        if quote_notes:
            warnings.extend(quote_notes)
        return AggregatedQuoteResult(
            rfq_context=rfq_context,
            tariff=tariff,
            route=route,
            compliance=compliance,
            quotation=quotation,
            warnings=warnings,
        )
