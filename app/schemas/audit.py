from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class WebsiteAuditRead(BaseModel):
    id: int
    company_id: int
    website_url: str
    http_status: int | None
    has_ssl: bool
    is_mobile_friendly: bool
    page_title: str | None
    meta_description: str | None
    h1: str | None
    load_time_ms: int | None
    has_contacts: bool
    has_messengers: bool
    has_order_button: bool
    has_analytics_detected: bool
    cms_detected: str | None
    problems_json: list[str]
    score: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

