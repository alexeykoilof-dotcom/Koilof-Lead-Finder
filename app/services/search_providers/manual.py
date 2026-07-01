from __future__ import annotations

import csv
from pathlib import Path

from app.models.enums import CompanySource
from app.schemas.company import CompanyDTO
from app.services.normalization import normalize_email, normalize_phone, normalize_telegram, normalize_text, normalize_url
from app.services.search_providers.base import BaseCompanySearchProvider


class ManualImportProvider(BaseCompanySearchProvider):
    source_name = "manual"

    def __init__(self, csv_path: str | Path | None = None) -> None:
        self.csv_path = Path(csv_path) if csv_path else None

    def search_companies(
        self,
        city: str,
        category: str | None = None,
        query: str | None = None,
        limit: int = 50,
    ) -> list[CompanyDTO]:
        if not self.csv_path:
            return []
        return self.from_csv(self.csv_path, default_city=city, default_category=category)[:limit]

    def from_csv(
        self,
        csv_path: str | Path,
        default_city: str | None = None,
        default_category: str | None = None,
    ) -> list[CompanyDTO]:
        path = Path(csv_path)
        rows: list[CompanyDTO] = []
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                rows.append(
                    CompanyDTO(
                        source=CompanySource.MANUAL,
                        source_external_id=normalize_text(row.get("source_external_id")),
                        name=normalize_text(row.get("name")) or "Unnamed company",
                        category=normalize_text(row.get("category")) or default_category,
                        city=normalize_text(row.get("city")) or default_city,
                        address=normalize_text(row.get("address")),
                        phone=normalize_phone(row.get("phone")),
                        email=normalize_email(row.get("email")),
                        telegram=normalize_telegram(row.get("telegram")),
                        website_url=normalize_url(row.get("website_url")),
                        rating=_float_or_none(row.get("rating")),
                        reviews_count=_int_or_none(row.get("reviews_count")),
                        raw_source_payload_json={"source": "manual_csv", "row": row},
                    )
                )
        return rows


def _float_or_none(value: str | None) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(str(value).replace(",", "."))
    except ValueError:
        return None


def _int_or_none(value: str | None) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(str(value).replace(",", ".")))
    except ValueError:
        return None

