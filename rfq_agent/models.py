from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime
from typing import Any


@dataclass
class CargoItem:
    description: str
    package_count: int | None = None
    weight_tons: float | None = None
    volume_cbm: float | None = None
    dimensions: list[str] = field(default_factory=list)
    commodity: str | None = None


@dataclass
class RFQContext:
    client_name: str
    client_email: str | None
    subject: str | None
    raw_text: str
    origins: list[str]
    destination: str
    final_delivery: str | None
    incoterms: str | None
    delivery_deadline: str | None
    cargo_items: list[CargoItem]
    cargo_type: str
    special_requirements: list[str] = field(default_factory=list)
    source_type: str = "text"
    requested_modes: list[str] = field(default_factory=list)
    hs_code_hint: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TariffLeg:
    origin: str
    destination: str
    mode: str
    rate_min: float
    rate_max: float
    currency: str
    validity_window: str
    surcharges: list[str]
    restrictions: list[str] = field(default_factory=list)


@dataclass
class TariffResearchResult:
    legs: list[TariffLeg]
    notes: list[str] = field(default_factory=list)


@dataclass
class RouteLeg:
    origin: str
    destination: str
    mode: str
    transit_time_days: str
    rationale: str


@dataclass
class RoutePlanResult:
    recommended_route: list[RouteLeg]
    total_transit_time: str
    mode_recommendation: str
    notes: list[str] = field(default_factory=list)


@dataclass
class ComplianceResult:
    likely_hs_codes: list[str]
    documentation_checklist: list[str]
    restrictions: list[str]
    notes: list[str] = field(default_factory=list)


@dataclass
class QuoteLineItem:
    category: str
    description: str
    amount: float
    currency: str = "EUR"


@dataclass
class Quotation:
    ref_number: str
    client_name: str
    quotation_date: str
    validity_date: str
    cargo_summary: str
    hs_code: str | None
    transport_breakdown: list[QuoteLineItem]
    port_handling_charges: list[QuoteLineItem]
    surcharges: list[QuoteLineItem]
    optional_services: list[QuoteLineItem]
    total_eur: float
    exchange_rate_note: str
    inclusions: list[str]
    exclusions: list[str]
    payment_terms: str
    footer: str = "Samer & Co. Shipping S.p.A., Trieste"


@dataclass
class AggregatedQuoteResult:
    rfq_context: RFQContext
    tariff: TariffResearchResult
    route: RoutePlanResult
    compliance: ComplianceResult
    quotation: Quotation
    warnings: list[str] = field(default_factory=list)


@dataclass
class CRMEntry:
    ref_number: str
    client_name: str
    date: str
    origin: str
    destination: str
    cargo_type: str
    total_quoted_eur: float
    status: str = "sent"
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())



def today_iso() -> str:
    return date.today().isoformat()
