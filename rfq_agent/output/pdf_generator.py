from __future__ import annotations

from pathlib import Path


from rfq_agent.models import AggregatedQuoteResult


class PDFGenerator:
    def generate(self, result: AggregatedQuoteResult, output_path: str) -> str:
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("reportlab is required for PDF generation.") from exc
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        pdf = canvas.Canvas(str(path), pagesize=A4)
        width, height = A4
        y = height - 50
        pdf.setFont("Helvetica-Bold", 14)
        pdf.drawString(40, y, f"Quotation {result.quotation.ref_number}")
        y -= 25
        pdf.setFont("Helvetica", 10)
        for line in [
            f"Client: {result.quotation.client_name}",
            f"Date: {result.quotation.quotation_date}",
            f"Validity: {result.quotation.validity_date}",
            f"Cargo: {result.quotation.cargo_summary}",
        ]:
            pdf.drawString(40, y, line)
            y -= 16
        y -= 8
        for item in result.quotation.transport_breakdown + result.quotation.port_handling_charges + result.quotation.surcharges + result.quotation.optional_services:
            pdf.drawString(40, y, f"- {item.description}: EUR {item.amount:,.2f}")
            y -= 14
            if y < 60:
                pdf.showPage()
                y = height - 50
        pdf.drawString(40, max(40, y - 10), f"Total EUR {result.quotation.total_eur:,.2f}")
        pdf.save()
        return str(path)
