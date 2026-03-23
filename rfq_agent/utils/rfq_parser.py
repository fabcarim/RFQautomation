from __future__ import annotations

import json
import re
from pathlib import Path


from rfq_agent.models import CargoItem, RFQContext

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
INCOTERM_RE = re.compile(r"\b(EXW|FCA|FAS|FOB|CFR|CIF|CPT|CIP|DPU|DAP|DDP)\b", re.IGNORECASE)
WEIGHT_RE = re.compile(r"(?:~|about|circa)?\s*(\d+(?:[.,]\d+)?)\s*(ton|tons|tonnes|t|kg)", re.IGNORECASE)
PACKAGE_RE = re.compile(r"(\d+)\s*(?:colli|packages|pieces|pkgs)", re.IGNORECASE)
DEADLINE_RE = re.compile(r"(?:deadline|entro|by)\s+([^\n.]+)", re.IGNORECASE)
ROUTE_RE = re.compile(r"da\s+(.+?)\s+a\s+(.+?)(?:\s+via\s+(mare|strada|air|road|sea|rail))?(?:$|\n)", re.IGNORECASE)
SUBJECT_RE = re.compile(r"^Oggetto:\s*(.+)$", re.MULTILINE)
FROM_RE = re.compile(r"^Da:\s*(.+)$", re.MULTILINE)


class RFQParsingError(ValueError):
    pass


class RFQParser:
    def parse_text(self, raw_text: str, source_type: str = "text") -> RFQContext:
        text = raw_text.strip()
        if not text:
            raise RFQParsingError("RFQ input is empty.")

        client_email = self._extract_email(text)
        client_name = self._extract_client_name(text, client_email)
        subject = self._extract_subject(text)
        origins, destination, requested_modes = self._extract_route(text)
        cargo_items = [self._extract_cargo_item(text)]
        deadline = self._extract_deadline(text)
        incoterms = self._extract_incoterm(text)
        final_delivery = self._extract_final_delivery(text, destination)
        cargo_type = self._infer_cargo_type(text)
        special_requirements = self._extract_special_requirements(text)

        return RFQContext(
            client_name=client_name,
            client_email=client_email,
            subject=subject,
            raw_text=text,
            origins=origins,
            destination=destination,
            final_delivery=final_delivery,
            incoterms=incoterms,
            delivery_deadline=deadline,
            cargo_items=cargo_items,
            cargo_type=cargo_type,
            special_requirements=special_requirements,
            source_type=source_type,
            requested_modes=requested_modes,
        )

    def parse_json(self, raw_json: str) -> RFQContext:
        payload = json.loads(raw_json)
        cargo_items = [CargoItem(**item) for item in payload.get("cargo_items", [])]
        return RFQContext(
            client_name=payload["client_name"],
            client_email=payload.get("client_email"),
            subject=payload.get("subject"),
            raw_text=payload.get("raw_text", raw_json),
            origins=payload["origins"],
            destination=payload["destination"],
            final_delivery=payload.get("final_delivery"),
            incoterms=payload.get("incoterms"),
            delivery_deadline=payload.get("delivery_deadline"),
            cargo_items=cargo_items,
            cargo_type=payload.get("cargo_type", "general"),
            special_requirements=payload.get("special_requirements", []),
            source_type="json",
            requested_modes=payload.get("requested_modes", []),
            hs_code_hint=payload.get("hs_code_hint"),
        )

    def parse_pdf(self, pdf_path: str | Path) -> RFQContext:
        try:
            import pdfplumber
        except ImportError as exc:  # pragma: no cover
            raise RFQParsingError("pdfplumber is required for PDF parsing.") from exc
        with pdfplumber.open(str(pdf_path)) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        return self.parse_text(text, source_type="pdf")

    def _extract_email(self, text: str) -> str | None:
        match = EMAIL_RE.search(text)
        return match.group(0) if match else None

    def _extract_subject(self, text: str) -> str | None:
        match = SUBJECT_RE.search(text)
        return match.group(1).strip() if match else None

    def _extract_client_name(self, text: str, email: str | None) -> str:
        if email:
            local = email.split("@")[0].replace(".", " ").replace("_", " ")
            return " ".join(part.capitalize() for part in local.split())
        from_match = FROM_RE.search(text)
        if from_match:
            return from_match.group(1).strip()
        return "Cliente"

    def _extract_route(self, text: str) -> tuple[list[str], str, list[str]]:
        route_match = ROUTE_RE.search(text)
        if route_match:
            origin = route_match.group(1).strip(" ,")
            destination = route_match.group(2).strip(" ,")
            modes = [self._normalize_mode(route_match.group(3))] if route_match.group(3) else []
        else:
            origin = self._extract_after_keyword(text, ["from", "origin", "da"])
            destination = self._extract_after_keyword(text, ["to", "destination", "a"])
            modes = []
        if not origin or not destination:
            raise RFQParsingError("Unable to determine origin and destination from RFQ input.")
        return [origin], destination, [mode for mode in modes if mode]


    def _normalize_mode(self, mode: str | None) -> str | None:
        if mode is None:
            return None
        normalized = mode.lower()
        mapping = {"mare": "sea", "sea": "sea", "strada": "road", "road": "road", "air": "air", "rail": "rail"}
        return mapping.get(normalized, normalized)

    def _extract_after_keyword(self, text: str, keywords: list[str]) -> str | None:
        for keyword in keywords:
            pattern = re.compile(rf"\b{keyword}\b[:\s]+([^\n,]+)", re.IGNORECASE)
            match = pattern.search(text)
            if match:
                return match.group(1).strip()
        return None

    def _extract_cargo_item(self, text: str) -> CargoItem:
        weight = None
        weight_match = WEIGHT_RE.search(text)
        if weight_match:
            value = float(weight_match.group(1).replace(",", "."))
            unit = weight_match.group(2).lower()
            weight = value / 1000 if unit == "kg" else value
        package_count = int(PACKAGE_RE.search(text).group(1)) if PACKAGE_RE.search(text) else None
        description = self._extract_description(text)
        return CargoItem(
            description=description,
            package_count=package_count,
            weight_tons=weight,
            commodity=description,
        )

    def _extract_description(self, text: str) -> str:
        for line in text.splitlines():
            lowered = line.lower()
            if any(token in lowered for token in ["merce", "material", "strutture", "cargo"]):
                return line.split(":", 1)[-1].strip() or line.strip()
        return "Project cargo"

    def _extract_deadline(self, text: str) -> str | None:
        match = DEADLINE_RE.search(text)
        return match.group(1).strip() if match else None

    def _extract_incoterm(self, text: str) -> str | None:
        match = INCOTERM_RE.search(text)
        return match.group(1).upper() if match else None

    def _extract_final_delivery(self, text: str, destination: str) -> str | None:
        for line in text.splitlines():
            if "→" in line or "->" in line:
                parts = re.split(r"→|->", line)
                if len(parts) >= 2:
                    return parts[-1].strip(" ,")
        if destination and destination.lower() in text.lower():
            return destination
        return None

    def _infer_cargo_type(self, text: str) -> str:
        lowered = text.lower()
        if any(token in lowered for token in ["heavy", "heavy lift", "850 ton", "project", "strutture metalliche"]):
            return "project cargo"
        if "oog" in lowered:
            return "oog"
        if "hazmat" in lowered or "imo" in lowered:
            return "dangerous goods"
        return "general cargo"

    def _extract_special_requirements(self, text: str) -> list[str]:
        lowered = text.lower()
        requirements: list[str] = []
        if "hazmat" in lowered or "imo" in lowered:
            requirements.append("dangerous goods review")
        if "temperature" in lowered:
            requirements.append("temperature control")
        if "oog" in lowered or "heavy" in lowered or "project cargo" in lowered or "850 ton" in lowered:
            requirements.append("heavy-lift / OOG handling")
        if "deadline" in lowered or "entro" in lowered:
            requirements.append("delivery deadline sensitivity")
        return requirements
