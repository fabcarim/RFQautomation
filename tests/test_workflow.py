from rfq_agent.orchestrator import RFQOrchestrator
from rfq_agent.output.email_formatter import EmailFormatter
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


def test_end_to_end(tmp_path):
    parser = RFQParser()
    rfq = parser.parse_text(EXAMPLE_RFQ)
    orchestrator = RFQOrchestrator(db_path=str(tmp_path / "quotes.db"))
    result = orchestrator.process(rfq)
    entry = orchestrator.save_to_crm(result)
    email = EmailFormatter().format_italian_email(result)

    assert rfq.client_name == "Paola Romano"
    assert rfq.origins == ["Ravenna"]
    assert result.compliance.likely_hs_codes[0] == "7308.90"
    assert result.route.recommended_route[0].destination == "Salonicco"
    assert result.quotation.total_eur > 0
    assert entry.status == "sent"
    assert "Cordiali saluti, [Nome]" in email
