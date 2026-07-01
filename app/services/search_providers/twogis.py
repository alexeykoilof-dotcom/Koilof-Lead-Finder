from __future__ import annotations

import httpx

from app.models.enums import CompanySource
from app.schemas.company import CompanyDTO
from app.services.normalization import normalize_phone, normalize_text, normalize_url
from app.services.search_providers.base import BaseCompanySearchProvider


class TwoGisSearchProvider(BaseCompanySearchProvider):
    source_name = "2gis"

    def __init__(self, api_key: str | None) -> None:
        self.api_key = api_key

    def search_companies(
        self,
        city: str,
        category: str | None = None,
        query: str | None = None,
        limit: int = 50,
    ) -> list[CompanyDTO]:
        if not self.api_key:
            return []

        text = " ".join(part for part in (city, category, query) if part)
        params = {
            "key": self.api_key,
            "q": text,
            "type": "branch",
            "page_size": min(limit, 50),
            "fields": "items.contact_groups,items.reviews,items.external_content,items.links",
        }
        with httpx.Client(timeout=20.0) as client:
            response = client.get("https://catalog.api.2gis.com/3.0/items", params=params)
            response.raise_for_status()
            payload = response.json()

        items = payload.get("result", {}).get("items", [])
        return [self._map_item(item, city=city, category=category) for item in items[:limit]]

    def _map_item(self, item: dict, city: str, category: str | None) -> CompanyDTO:
        contact_groups = item.get("contact_groups") or []
        phone = None
        website = None
        email = None
        for group in contact_groups:
            for contact in group.get("contacts", []):
                ctype = contact.get("type")
                value = contact.get("value") or contact.get("text")
                if ctype == "phone" and not phone:
                    phone = value
                elif ctype == "website" and not website:
                    website = value
                elif ctype == "email" and not email:
                    email = value
        reviews = item.get("reviews") or {}
        return CompanyDTO(
            source=CompanySource.TWOGIS,
            source_external_id=str(item.get("id")) if item.get("id") else None,
            name=normalize_text(item.get("name")) or "Unnamed company",
            category=category or normalize_text(item.get("rubrics", [{}])[0].get("name") if item.get("rubrics") else None),
            city=city,
            address=normalize_text(item.get("address_name") or item.get("full_name")),
            phone=normalize_phone(phone),
            email=email,
            website_url=normalize_url(website),
            rating=_float_or_none(reviews.get("general_rating")),
            reviews_count=_int_or_none(reviews.get("general_review_count")),
            raw_source_payload_json=item,
        )


def _float_or_none(value) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _int_or_none(value) -> int | None:
    try:
        return int(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None

