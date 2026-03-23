from __future__ import annotations

from rfq_agent.models import AggregatedQuoteResult


class EmailFormatter:
    def format_italian_email(self, result: AggregatedQuoteResult) -> str:
        q = result.quotation
        lines = [
            f"Gentile {result.rfq_context.client_name},",
            "in riferimento alla Vostra richiesta, riportiamo di seguito la nostra proposta quotativa per il trasporto indicato.",
            f"La soluzione proposta copre la tratta {result.rfq_context.origins[0]} → {result.rfq_context.destination} con consegna finale a {result.rfq_context.final_delivery or result.rfq_context.destination}.",
            "",
            "| Voce | Importo EUR |",
            "| --- | ---: |",
        ]
        for item in q.transport_breakdown + q.port_handling_charges + q.surcharges + q.optional_services:
            lines.append(f"| {item.description} | {item.amount:,.2f} |")
        lines.extend(
            [
                f"| **Totale quotato** | **{q.total_eur:,.2f}** |",
                "",
                "Inclusioni principali: " + "; ".join(q.inclusions) + ".",
                "Esclusioni principali: " + "; ".join(q.exclusions) + ".",
                f"Validità offerta: fino al {q.validity_date}.",
                "Cordiali saluti, [Nome]",
            ]
        )
        return "\n".join(lines)
