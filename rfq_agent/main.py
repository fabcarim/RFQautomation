from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from rfq_agent.orchestrator import RFQOrchestrator
from rfq_agent.output.email_formatter import EmailFormatter
from rfq_agent.output.pdf_generator import PDFGenerator
from rfq_agent.utils.rfq_parser import RFQParser

EXAMPLE_RFQ = """Da: paola.romano@boldrocchi.com
Oggetto: Quotazione trasporto Ptolemais V Power Plant
Buongiorno,
ho bisogno di una quotazione per il trasporto dei seguenti materiali:

Strutture metalliche (138 colli, ~850 ton) da Ravenna a Salonicco via mare
Consegna finale porto Salonicco → Ptolemais (circa 90 km, strada)
Incoterms richiesti: DAP Ptolemais
Deadline consegna: entro fine maggio
Merce: strutture in acciaio per centrale termoelettrica
Grazie
"""


def render_line_items(items):
    return [{"category": i.category, "description": i.description, "amount": i.amount, "currency": i.currency} for i in items]


def main() -> None:
    st.set_page_config(page_title="RFQ Agent Orchestrator", layout="wide")
    st.title("RFQ Agent Orchestrator — Freight Forwarding")

    parser = RFQParser()
    orchestrator = RFQOrchestrator()
    email_formatter = EmailFormatter()
    pdf_generator = PDFGenerator()

    tab_input, tab_preview, tab_history = st.tabs(["Input", "Quotation Preview", "CRM History"])

    with tab_input:
        input_mode = st.radio("RFQ source", ["Email text", "PDF upload", "Structured JSON"], horizontal=True)
        rfq_context = None
        if input_mode == "Email text":
            raw_text = st.text_area("Paste RFQ email", value=EXAMPLE_RFQ, height=280)
            if st.button("Parse & Quote", type="primary"):
                rfq_context = parser.parse_text(raw_text, source_type="text")
        elif input_mode == "PDF upload":
            uploaded = st.file_uploader("Upload RFQ PDF", type=["pdf"])
            if uploaded and st.button("Parse PDF & Quote", type="primary"):
                temp_path = Path("data") / uploaded.name
                temp_path.write_bytes(uploaded.getbuffer())
                rfq_context = parser.parse_pdf(temp_path)
        else:
            raw_json = st.text_area(
                "Paste structured RFQ JSON",
                value=json.dumps({
                    "client_name": "Paola Romano",
                    "client_email": "paola.romano@boldrocchi.com",
                    "origins": ["Ravenna"],
                    "destination": "Salonicco",
                    "final_delivery": "Ptolemais",
                    "incoterms": "DAP",
                    "delivery_deadline": "fine maggio",
                    "cargo_items": [{"description": "Strutture in acciaio per centrale termoelettrica", "package_count": 138, "weight_tons": 850}],
                    "cargo_type": "project cargo",
                    "special_requirements": ["heavy-lift / OOG handling"],
                }, indent=2, ensure_ascii=False),
                height=280,
            )
            if st.button("Process JSON RFQ", type="primary"):
                rfq_context = parser.parse_json(raw_json)

        if rfq_context is not None:
            result = orchestrator.process(rfq_context)
            st.session_state["latest_result"] = result
            orchestrator.save_to_crm(result)
            st.success(f"Quotation {result.quotation.ref_number} generated and saved to CRM.")
            st.json(rfq_context.to_dict())

    with tab_preview:
        result = st.session_state.get("latest_result")
        if not result:
            st.info("Generate a quotation from the Input tab to preview the output.")
        else:
            st.subheader(result.quotation.ref_number)
            st.write({
                "client": result.quotation.client_name,
                "date": result.quotation.quotation_date,
                "validity": result.quotation.validity_date,
                "cargo_summary": result.quotation.cargo_summary,
                "hs_code": result.quotation.hs_code,
                "total_eur": result.quotation.total_eur,
            })
            st.dataframe(render_line_items(result.quotation.transport_breakdown + result.quotation.port_handling_charges + result.quotation.surcharges + result.quotation.optional_services), use_container_width=True)
            st.markdown("### Email draft")
            st.markdown(email_formatter.format_italian_email(result))
            pdf_path = pdf_generator.generate(result, f"data/{result.quotation.ref_number}.pdf")
            st.download_button("Download PDF quotation", data=Path(pdf_path).read_bytes(), file_name=Path(pdf_path).name)
            if result.warnings:
                st.warning("\n".join(result.warnings))

    with tab_history:
        history = orchestrator.crm_history()
        if history:
            st.dataframe(history, use_container_width=True)
        else:
            st.info("No CRM entries saved yet.")


if __name__ == "__main__":
    main()
