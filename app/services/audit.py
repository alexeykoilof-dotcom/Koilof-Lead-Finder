from __future__ import annotations

import re
import time
from dataclasses import dataclass

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from app.models import Company, WebsiteAudit
from app.services.normalization import normalize_url


CONTACT_RE = re.compile(r"(\+?\d[\d\s().-]{8,}\d)|([\w.+-]+@[\w.-]+\.[a-zа-я]{2,})", re.IGNORECASE)
MESSENGER_RE = re.compile(r"(t\.me|telegram|whatsapp|wa\.me|vk\.com|viber)", re.IGNORECASE)
CTA_RE = re.compile(r"(оставить заявку|записаться|заказать|получить консультацию|рассчитать|обратный звонок|купить)", re.IGNORECASE)


@dataclass
class ParsedPage:
    status_code: int | None
    final_url: str
    html: str
    load_time_ms: int


class WebsiteAuditService:
    def __init__(self, db: Session | None = None, timeout_seconds: float = 15.0) -> None:
        self.db = db
        self.timeout_seconds = timeout_seconds

    def audit_company(self, company: Company) -> WebsiteAudit:
        url = normalize_url(company.website_url)
        if not url:
            audit = WebsiteAudit(
                company_id=company.id,
                website_url="",
                problems_json=["website_missing"],
                score=50,
            )
            return self._save(audit)

        try:
            page = self.fetch_page(url)
            audit = self.analyze_page(company.id, page)
        except httpx.HTTPError as exc:
            audit = WebsiteAudit(
                company_id=company.id,
                website_url=url,
                http_status=getattr(getattr(exc, "response", None), "status_code", None),
                has_ssl=url.startswith("https://"),
                problems_json=["website_unavailable"],
                score=45,
            )
        return self._save(audit)

    def fetch_page(self, url: str) -> ParsedPage:
        start = time.perf_counter()
        with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True, headers={"User-Agent": "KoilofLeadFinder/0.1"}) as client:
            response = client.get(url)
            elapsed = int((time.perf_counter() - start) * 1000)
            response.raise_for_status()
            return ParsedPage(
                status_code=response.status_code,
                final_url=str(response.url),
                html=response.text[:1_000_000],
                load_time_ms=elapsed,
            )

    def analyze_page(self, company_id: int, page: ParsedPage) -> WebsiteAudit:
        soup = BeautifulSoup(page.html, "html.parser")
        title = _text(soup.title.string if soup.title else None)
        description_tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
        description = _text(description_tag.get("content") if description_tag else None)
        h1_tag = soup.find("h1")
        h1 = _text(h1_tag.get_text(" ", strip=True) if h1_tag else None)
        text = soup.get_text(" ", strip=True)
        has_viewport = bool(soup.find("meta", attrs={"name": re.compile("^viewport$", re.I)}))
        has_contacts = bool(CONTACT_RE.search(text))
        has_messengers = bool(MESSENGER_RE.search(page.html))
        has_order_button = bool(CTA_RE.search(text))
        has_analytics = any(marker in page.html.lower() for marker in ("google-analytics", "gtag(", "ym(", "yandex.metrika"))
        cms = self.detect_cms(page.html)

        problems = []
        if not page.final_url.startswith("https://"):
            problems.append("no_https")
        if not has_viewport:
            problems.append("not_mobile_friendly")
        if not title:
            problems.append("empty_title")
        if not description:
            problems.append("missing_meta_description")
        if not h1:
            problems.append("missing_h1")
        if not has_contacts:
            problems.append("missing_contacts")
        if not has_order_button:
            problems.append("missing_cta")
        if page.load_time_ms > 3000:
            problems.append("slow_page")
        if cms in {"Joomla", "Bitrix", "uCoz"}:
            problems.append("legacy_cms_detected")

        return WebsiteAudit(
            company_id=company_id,
            website_url=page.final_url,
            http_status=page.status_code,
            has_ssl=page.final_url.startswith("https://"),
            is_mobile_friendly=has_viewport,
            page_title=title,
            meta_description=description,
            h1=h1,
            load_time_ms=page.load_time_ms,
            has_contacts=has_contacts,
            has_messengers=has_messengers,
            has_order_button=has_order_button,
            has_analytics_detected=has_analytics,
            cms_detected=cms,
            problems_json=problems,
            score=self.score_problems(problems),
        )

    def detect_cms(self, html: str) -> str | None:
        lower = html.lower()
        markers = {
            "WordPress": ("wp-content", "wp-json"),
            "Tilda": ("tilda", "t-records"),
            "Bitrix": ("bitrix", "bx24"),
            "Joomla": ("joomla",),
            "uCoz": ("ucoz",),
            "Wix": ("wixstatic",),
        }
        for cms, needles in markers.items():
            if any(needle in lower for needle in needles):
                return cms
        return None

    def score_problems(self, problems: list[str]) -> int:
        weights = {
            "website_missing": 50,
            "website_unavailable": 45,
            "no_https": 20,
            "not_mobile_friendly": 25,
            "empty_title": 10,
            "missing_meta_description": 10,
            "missing_h1": 10,
            "missing_contacts": 20,
            "missing_cta": 20,
            "slow_page": 15,
            "legacy_cms_detected": 15,
        }
        return min(100, sum(weights.get(problem, 0) for problem in problems))

    def _save(self, audit: WebsiteAudit) -> WebsiteAudit:
        if not self.db:
            return audit
        self.db.add(audit)
        self.db.commit()
        self.db.refresh(audit)
        return audit


def _text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = re.sub(r"\s+", " ", value).strip()
    return cleaned or None

