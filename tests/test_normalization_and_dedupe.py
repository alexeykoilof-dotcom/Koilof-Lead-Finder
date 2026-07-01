from __future__ import annotations

from app.models.enums import CompanySource
from app.schemas.company import CompanyDTO
from app.services.normalization import normalize_phone, normalize_url
from app.services.search_service import CompanySearchService


def test_normalizes_company_contacts():
    assert normalize_phone("8 (999) 111-22-33") == "+79991112233"
    assert normalize_url("www.example.ru/") == "https://example.ru"


def test_deduplicates_by_phone(db_session):
    service = CompanySearchService(db_session)
    companies = service.save_companies(
        [
            CompanyDTO(source=CompanySource.MANUAL, name="Alpha", phone="+7 999 111-22-33", address="A"),
            CompanyDTO(source=CompanySource.MANUAL, name="Alpha copy", phone="8 (999) 111-22-33", website_url="alpha.example"),
        ]
    )

    assert companies[0].id == companies[1].id
    assert companies[0].website_url == "https://alpha.example"

