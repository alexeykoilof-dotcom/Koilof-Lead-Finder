from __future__ import annotations

from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.models import Company, MessageDraft, WebsiteAudit
from app.models.enums import MessageChannel


PROBLEM_TEXT = {
    "website_missing": "не нашел отдельный сайт, куда можно отправлять клиентов из карт",
    "website_unavailable": "сайт не открылся при быстрой проверке",
    "no_https": "сайт открывается без защищенного HTTPS",
    "not_mobile_friendly": "на главной странице не видно базовой мобильной адаптации",
    "empty_title": "пустой или слабый title",
    "missing_meta_description": "нет meta description для нормального сниппета в поиске",
    "missing_h1": "не найден понятный H1 на главной странице",
    "missing_contacts": "контакты не считываются быстро с главной страницы",
    "missing_cta": "не нашел заметной кнопки заявки или записи",
    "slow_page": "страница загружается медленнее комфортного порога",
    "legacy_cms_detected": "есть признаки устаревшей CMS или старой сборки сайта",
}


class MessageGenerationService:
    def __init__(self, db: Session | None = None, generated_by: str = "template") -> None:
        self.db = db
        self.generated_by = generated_by

    def generate(self, company: Company, channel: MessageChannel = MessageChannel.EMAIL) -> MessageDraft:
        audit = company.audits[-1] if company.audits else None
        subject = f"{company.name}: заметил пару проблем на сайте" if channel == MessageChannel.EMAIL else None
        message_text = self.render_template(company, audit)
        draft = MessageDraft(
            company_id=company.id,
            channel=channel,
            subject=subject,
            message_text=message_text,
            generated_by=self.generated_by,
        )
        if self.db:
            self.db.add(draft)
            self.db.commit()
            self.db.refresh(draft)
        return draft

    def render_template(self, company: Company, audit: WebsiteAudit | None = None) -> str:
        source = company.source.value.replace("_", " ")
        domain = domain_from_url(company.website_url) if company.website_url else "сайт не указан"
        problems = self.select_problem_lines(audit)
        strength = self.company_strength(company)
        offer = self.offer_for(company, audit)
        lines = [
            "Здравствуйте.",
            "",
            f"Я Алексей, Koilof. Посмотрел вашу компанию в {source} и сайт {domain}.",
        ]
        if strength:
            lines.extend(["", strength])
        lines.extend(
            [
                "",
                "Заметил несколько моментов, которые могут мешать заявкам:",
                *[f"- {problem}" for problem in problems],
                "",
                "Это не критика ради критики. По опыту такие вещи часто снижают доверие и мешают клиенту быстро оставить заявку.",
                "",
                f"Можем помочь с этим аккуратно: {offer}.",
                "",
                "Если актуально, напишите, я пришлю 3-5 конкретных рекомендаций по вашему сайту.",
                "",
                "Если неактуально, просто ответьте «не интересно», больше писать не будем.",
                "",
                "С уважением,",
                "Алексей",
                "Koilof",
            ]
        )
        return "\n".join(lines)

    def select_problem_lines(self, audit: WebsiteAudit | None) -> list[str]:
        if not audit:
            return [
                "нет свежего аудита сайта в базе",
                "перед отправкой лучше вручную проверить сайт и уточнить формулировки",
            ]
        problems = [PROBLEM_TEXT.get(problem, problem) for problem in audit.problems_json]
        if not problems:
            problems = ["критичных технических проблем не видно, можно сфокусироваться на структуре заявки и первом экране"]
        return problems[:4]

    def company_strength(self, company: Company) -> str | None:
        if company.rating and company.reviews_count:
            return f"Видно, что у компании уже есть база доверия: рейтинг {company.rating:g} и {company.reviews_count} отзывов."
        return None

    def offer_for(self, company: Company, audit: WebsiteAudit | None) -> str:
        problems = set(audit.problems_json if audit else [])
        if "website_missing" in problems or not company.website_url:
            return "быстро собрать понятный лендинг под вашу нишу и заявки"
        if {"not_mobile_friendly", "missing_cta", "missing_contacts"} & problems:
            return "поправить мобильную версию, заявки и контактные точки"
        if {"missing_meta_description", "missing_h1", "empty_title"} & problems:
            return "навести порядок в SEO-базе, структуре главной и первом экране"
        return "сделать короткий аудит и показать, что даст лучший эффект без лишней переделки"


def domain_from_url(url: str | None) -> str:
    if not url:
        return "сайт не указан"
    parsed = urlparse(url)
    return parsed.netloc or url

