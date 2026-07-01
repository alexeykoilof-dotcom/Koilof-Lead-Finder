from __future__ import annotations

from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session

from app.models import Company
from app.models.enums import CompanySource
from app.schemas.company import CompanyDTO
from app.services.normalization import normalize_email, normalize_phone, normalize_telegram, normalize_text, normalize_url


class CompanySearchService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save_companies(self, companies: list[CompanyDTO]) -> list[Company]:
        saved: list[Company] = []
        for dto in companies:
            normalized = self.normalize_dto(dto)
            existing = self.find_duplicate(normalized)
            if existing:
                saved.append(self.update_missing_fields(existing, normalized))
            else:
                company = Company(**normalized.model_dump())
                self.db.add(company)
                self.db.flush()
                saved.append(company)
        self.db.commit()
        return saved

    def normalize_dto(self, dto: CompanyDTO) -> CompanyDTO:
        return dto.model_copy(
            update={
                "name": normalize_text(dto.name) or "Unnamed company",
                "category": normalize_text(dto.category),
                "city": normalize_text(dto.city),
                "address": normalize_text(dto.address),
                "phone": normalize_phone(dto.phone),
                "email": normalize_email(dto.email),
                "telegram": normalize_telegram(dto.telegram),
                "website_url": normalize_url(dto.website_url),
            }
        )

    def find_duplicate(self, dto: CompanyDTO) -> Company | None:
        checks = []
        if dto.source_external_id:
            checks.append((Company.source == dto.source) & (Company.source_external_id == dto.source_external_id))
        if dto.phone:
            checks.append(Company.phone == dto.phone)
        if dto.website_url:
            checks.append(Company.website_url == dto.website_url)
        if dto.name and dto.address:
            checks.append((Company.name == dto.name) & (Company.address == dto.address))
        if not checks:
            return None
        query: Select[tuple[Company]] = select(Company).where(or_(*checks)).limit(1)
        return self.db.execute(query).scalar_one_or_none()

    def update_missing_fields(self, company: Company, dto: CompanyDTO) -> Company:
        for field, value in dto.model_dump().items():
            if value is not None and getattr(company, field) in (None, "", {}):
                setattr(company, field, value)
        self.db.add(company)
        self.db.flush()
        return company

    def manual_create(self, dto: CompanyDTO) -> Company:
        if dto.source != CompanySource.MANUAL:
            dto = dto.model_copy(update={"source": CompanySource.MANUAL})
        return self.save_companies([dto])[0]

