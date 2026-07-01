from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Company, LeadScore, MessageDraft, SuppressionList
from app.models.enums import LeadPriority, MessageStatus
from app.schemas.stats import DashboardStats


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def stats(self) -> DashboardStats:
        return DashboardStats(
            companies_total=self.count(select(func.count(Company.id))),
            high_priority=self.count(select(func.count(LeadScore.id)).where(LeadScore.priority == LeadPriority.HIGH)),
            drafts=self.count(select(func.count(MessageDraft.id)).where(MessageDraft.status == MessageStatus.DRAFT)),
            approved=self.count(select(func.count(MessageDraft.id)).where(MessageDraft.status == MessageStatus.APPROVED)),
            sent=self.count(select(func.count(MessageDraft.id)).where(MessageDraft.status == MessageStatus.SENT)),
            suppressed=self.count(select(func.count(SuppressionList.id))),
        )

    def count(self, query) -> int:
        return int(self.db.execute(query).scalar_one() or 0)

