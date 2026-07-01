from __future__ import annotations

from app.models import Company
from app.models.enums import CompanySource, LeadPriority
from app.services.audit import ParsedPage, WebsiteAuditService
from app.services.scoring import LeadScoringService


def test_audit_detects_missing_basics():
    html = "<html><head><title></title></head><body><h2>Services</h2><p>No phone here</p></body></html>"
    audit = WebsiteAuditService().analyze_page(
        1,
        ParsedPage(status_code=200, final_url="http://example.ru", html=html, load_time_ms=3500),
    )

    assert "no_https" in audit.problems_json
    assert "not_mobile_friendly" in audit.problems_json
    assert "missing_meta_description" in audit.problems_json
    assert "missing_h1" in audit.problems_json
    assert "slow_page" in audit.problems_json
    assert audit.score >= 60


def test_scoring_priority_for_company_without_site():
    company = Company(id=1, source=CompanySource.MANUAL, name="No Site LLC")
    score = LeadScoringService().score_company(company)

    assert score.score == 50
    assert score.priority == LeadPriority.MEDIUM
    assert "website_missing" in score.reason

