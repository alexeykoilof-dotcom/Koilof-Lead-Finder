from __future__ import annotations

import pytest

from app.models import Company, MessageDraft, SuppressionList, WebsiteAudit
from app.models.enums import CompanySource, MessageChannel, MessageStatus
from app.services.message_generation import MessageGenerationService
from app.services.sending import SendingBlockedError, SendingService


def test_message_generation_mentions_specific_problems():
    company = Company(
        id=1,
        source=CompanySource.MANUAL,
        name="Clinic Good Smile",
        city="Москва",
        website_url="https://good-smile.example",
        rating=4.6,
        reviews_count=87,
    )
    company.audits = [
        WebsiteAudit(
            company_id=1,
            website_url="https://good-smile.example",
            problems_json=["missing_cta", "not_mobile_friendly"],
            score=45,
        )
    ]

    draft = MessageGenerationService().generate(company)

    assert draft.subject == "Clinic Good Smile: заметил пару проблем на сайте"
    assert "не нашел заметной кнопки заявки" in draft.message_text
    assert "не интересно" in draft.message_text


def test_sending_requires_approval(db_session):
    company = Company(source=CompanySource.MANUAL, name="Alpha", email="a@example.test")
    draft = MessageDraft(company=company, channel=MessageChannel.EMAIL, message_text="Hello", status=MessageStatus.DRAFT)
    db_session.add_all([company, draft])
    db_session.commit()

    with pytest.raises(SendingBlockedError):
        SendingService(db_session, dry_run=True).send(draft)


def test_suppression_skips_approved_message(db_session):
    company = Company(source=CompanySource.MANUAL, name="Alpha", email="a@example.test")
    draft = MessageDraft(company=company, channel=MessageChannel.EMAIL, message_text="Hello", status=MessageStatus.APPROVED)
    db_session.add_all([company, draft])
    db_session.flush()
    db_session.add(SuppressionList(company_id=company.id, contact=None, reason="opt-out"))
    db_session.commit()

    sent = SendingService(db_session, dry_run=True).send(draft)

    assert sent.status == MessageStatus.SKIPPED

