from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import CompanySource


class CompanyDTO(BaseModel):
    source: CompanySource
    source_external_id: str | None = None
    name: str
    category: str | None = None
    city: str | None = None
    address: str | None = None
    phone: str | None = None
    email: str | None = None
    telegram: str | None = None
    website_url: str | None = None
    rating: float | None = None
    reviews_count: int | None = None
    raw_source_payload_json: dict[str, Any] | None = None


class SearchRequest(BaseModel):
    city: str
    category: str | None = None
    query: str | None = None
    source: str = Field(default="manual", pattern="^(manual|2gis|twogis|yandex|yandex_maps|both)$")
    limit: int = Field(default=50, ge=1, le=200)


class CompanyCreate(CompanyDTO):
    pass


class CompanyRead(CompanyDTO):
    id: int
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SuppressRequest(BaseModel):
    contact: str | None = None
    reason: str = "manual opt-out"


class CompanyStatusUpdate(BaseModel):
    status: str

