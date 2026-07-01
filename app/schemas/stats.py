from __future__ import annotations

from pydantic import BaseModel


class DashboardStats(BaseModel):
    companies_total: int
    high_priority: int
    drafts: int
    approved: int
    sent: int
    suppressed: int

