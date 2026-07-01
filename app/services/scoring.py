from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Company, LeadScore, WebsiteAudit
from app.models.enums import LeadPriority


class LeadScoringService:
    def __init__(self, db: Session | None = None) -> None:
        self.db = db

    def score_company(self, company: Company, audit: WebsiteAudit | None = None) -> LeadScore:
        latest_audit = audit or (company.audits[-1] if company.audits else None)
        score = 0
        reasons: list[str] = []

        if not company.website_url:
            score += 50
            reasons.append("website_missing")
        elif latest_audit:
            if "website_unavailable" in latest_audit.problems_json:
                score += 45
                reasons.append("website_unavailable")
            if not latest_audit.has_ssl:
                score += 20
                reasons.append("no_https")
            if not latest_audit.is_mobile_friendly:
                score += 25
                reasons.append("not_mobile_friendly")
            for marker in ("empty_title", "missing_meta_description", "missing_h1"):
                if marker in latest_audit.problems_json:
                    score += 10
                    reasons.append(marker)
            if not latest_audit.has_contacts or not latest_audit.has_order_button:
                score += 20
                reasons.append("missing_contacts_or_cta")
            if latest_audit.load_time_ms and latest_audit.load_time_ms > 3000:
                score += 15
                reasons.append("slow_page")
            if "legacy_cms_detected" in latest_audit.problems_json:
                score += 15
                reasons.append("legacy_cms_detected")

        if company.rating is not None and company.reviews_count is not None:
            if company.rating < 4.0 and company.reviews_count >= 20:
                score += 10
                reasons.append("reputation_packaging_opportunity")

        final_score = min(score, 100)
        result = LeadScore(
            company_id=company.id,
            score=final_score,
            reason=", ".join(reasons) or "no_significant_issues_detected",
            priority=self.priority_for_score(final_score),
        )
        if self.db:
            self.db.add(result)
            self.db.commit()
            self.db.refresh(result)
        return result

    def priority_for_score(self, score: int) -> LeadPriority:
        if score >= 60:
            return LeadPriority.HIGH
        if score >= 30:
            return LeadPriority.MEDIUM
        return LeadPriority.LOW

