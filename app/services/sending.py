from __future__ import annotations

import smtplib
import time
from datetime import UTC, datetime
from email.message import EmailMessage

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import ContactHistory, MessageDraft, SuppressionList
from app.models.enums import MessageChannel, MessageStatus


class SendingBlockedError(RuntimeError):
    pass


class SendingService:
    def __init__(self, db: Session, dry_run: bool | None = None) -> None:
        self.db = db
        self.dry_run = settings.dry_run if dry_run is None else dry_run

    def approve(self, draft: MessageDraft) -> MessageDraft:
        if draft.status == MessageStatus.SENT:
            raise SendingBlockedError("sent messages cannot be approved again")
        draft.status = MessageStatus.APPROVED
        draft.approved_at = datetime.now(UTC)
        self.db.add(draft)
        self.db.commit()
        self.db.refresh(draft)
        return draft

    def send(self, draft: MessageDraft) -> MessageDraft:
        if draft.status != MessageStatus.APPROVED:
            raise SendingBlockedError("message must be approved before sending")
        if self.is_suppressed(draft):
            return self.mark_skipped(draft, "suppressed")
        if self.has_previous_sent_message(draft):
            return self.mark_skipped(draft, "duplicate_contact")
        if draft.channel == MessageChannel.EMAIL and self.daily_email_limit_reached():
            raise SendingBlockedError("daily email limit reached")

        if self.dry_run:
            self.record_history(draft, "dry_run_sent")
        elif draft.channel == MessageChannel.EMAIL:
            self.send_email(draft)
            self.record_history(draft, "sent")
        elif draft.channel == MessageChannel.TELEGRAM:
            return self.mark_skipped(draft, "telegram_first_contact_not_supported")

        draft.status = MessageStatus.SENT
        draft.sent_at = datetime.now(UTC)
        self.db.add(draft)
        self.db.commit()
        self.db.refresh(draft)
        return draft

    def send_approved_batch(self, limit: int = 10) -> list[MessageDraft]:
        drafts = self.db.execute(
            select(MessageDraft).where(MessageDraft.status == MessageStatus.APPROVED).order_by(MessageDraft.approved_at).limit(limit)
        ).scalars().all()
        sent: list[MessageDraft] = []
        for index, draft in enumerate(drafts):
            sent.append(self.send(draft))
            if index < len(drafts) - 1 and settings.send_delay_seconds > 0 and not self.dry_run:
                time.sleep(settings.send_delay_seconds)
        return sent

    def is_suppressed(self, draft: MessageDraft) -> bool:
        company = draft.company
        contacts = [contact for contact in (company.email, company.telegram, company.phone) if contact]
        query = select(SuppressionList).where(
            SuppressionList.company_id == company.id,
            or_(SuppressionList.contact.is_(None), SuppressionList.contact.in_(contacts)),
        )
        return self.db.execute(query).first() is not None

    def has_previous_sent_message(self, draft: MessageDraft) -> bool:
        query = select(ContactHistory).where(
            ContactHistory.company_id == draft.company_id,
            ContactHistory.status.in_(["sent", "dry_run_sent"]),
        )
        return self.db.execute(query).first() is not None

    def daily_email_limit_reached(self) -> bool:
        today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        sent_today = self.db.execute(
            select(func.count(ContactHistory.id)).where(
                ContactHistory.channel == MessageChannel.EMAIL.value,
                ContactHistory.status.in_(["sent", "dry_run_sent"]),
                ContactHistory.created_at >= today_start,
            )
        ).scalar_one()
        return sent_today >= settings.daily_email_limit

    def mark_skipped(self, draft: MessageDraft, reason: str) -> MessageDraft:
        draft.status = MessageStatus.SKIPPED
        self.record_history(draft, reason)
        self.db.add(draft)
        self.db.commit()
        self.db.refresh(draft)
        return draft

    def record_history(self, draft: MessageDraft, status: str) -> ContactHistory:
        history = ContactHistory(
            company_id=draft.company_id,
            channel=draft.channel.value,
            message_draft_id=draft.id,
            status=status,
        )
        self.db.add(history)
        self.db.flush()
        return history

    def send_email(self, draft: MessageDraft) -> None:
        company = draft.company
        if not company.email:
            raise SendingBlockedError("company has no email")
        if not settings.smtp_host or not settings.smtp_from_email:
            raise SendingBlockedError("SMTP is not configured")

        msg = EmailMessage()
        msg["Subject"] = draft.subject or "Koilof"
        msg["From"] = f"{settings.smtp_from_name} <{settings.smtp_from_email}>"
        recipient = settings.outreach_review_email if settings.outreach_review_mode else company.email
        if not recipient:
            raise SendingBlockedError("review recipient is not configured")
        msg["To"] = recipient
        if settings.outreach_review_mode:
            msg["Reply-To"] = settings.smtp_from_email
            body = (
                "РЕЖИМ ПРОВЕРКИ: письмо отправлено вам, а не компании.\n"
                f"Кому должно уйти после ручного подтверждения: {company.email}\n"
                f"Компания: {company.name}\n\n"
                f"{draft.message_text}"
            )
        else:
            body = draft.message_text
        msg.set_content(body)

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.starttls()
            if settings.smtp_user and settings.smtp_password:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(msg)
