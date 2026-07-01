from __future__ import annotations

import httpx

from app.models.enums import CompanySource
from app.schemas.company import CompanyDTO
from app.services.normalization import normalize_phone, normalize_text, normalize_url
from app.services.search_providers.base import BaseCompanySearchProvider


class YandexMapsSearchProvider(BaseCompanySearchProvider):
    source_name = "yandex_maps"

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
            "apikey": self.api_key,
            "text": text,
            "lang": "ru_RU",
            "results": min(limit, 50),
            "type": "biz",
        }
        with httpx.Client(timeout=20.0) as client:
            response = client.get("https://search-maps.yandex.ru/v1/", params=params)
            response.raise_for_status()
            payload = response.json()

        features = payload.get("features", [])
        return [self._map_feature(feature, city=city, category=category) for feature in features[:limit]]

    def _map_feature(self, feature: dict, city: str, category: str | None) -> CompanyDTO:
        properties = feature.get("properties") or {}
        company_meta = properties.get("CompanyMetaData") or {}
        phones = company_meta.get("Phones") or []
        urls = company_meta.get("Links") or []
        categories = company_meta.get("Categories") or []
        return CompanyDTO(
            source=CompanySource.YANDEX_MAPS,
            source_external_id=normalize_text(company_meta.get("id")),
            name=normalize_text(company_meta.get("name") or properties.get("name")) or "Unnamed company",
            category=category or normalize_text(categories[0].get("name") if categories else None),
            city=city,
            address=normalize_text(company_meta.get("address") or properties.get("description")),
            phone=normalize_phone(phones[0].get("formatted") if phones else None),
            website_url=normalize_url(urls[0].get("href") if urls else None),
            rating=_float_or_none(company_meta.get("Rating")),
            reviews_count=_int_or_none(company_meta.get("Reviews", {}).get("count")),
            raw_source_payload_json=feature,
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

