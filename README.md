# RFQ Agent Orchestrator

Multi-agent freight forwarding quotation workflow for Samer & Co. Shipping.

## Run

```bash
pip install -r requirements.txt
streamlit run rfq_agent/main.py
```

If `ANTHROPIC_API_KEY` is not configured, the specialist agents fall back to deterministic offline mock responses so the full workflow can still be tested locally.
