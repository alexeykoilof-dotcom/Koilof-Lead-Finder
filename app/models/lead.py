from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import CompanySource, LeadPriority, MessageChannel, MessageStatus


def enum_values(enum_cls):
    return [member.value for member in enum_cls]


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Company(TimestampMixin, Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[CompanySource] = mapped_column(Enum(CompanySource, values_callable=enum_values), nullable=False)
    source_external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str | None] = mapped_column(String(255), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(100), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    telegram: Mapped[str | None] = mapped_column(String(255), nullable=True)
    website_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    reviews_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="new", nullable=False)
    raw_source_payload_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    audits: Mapped[list[WebsiteAudit]] = relationship(back_populates="company", cascade="all, delete-orphan")
    lead_scores: Mapped[list[LeadScore]] = relationship(back_populates="company", cascade="all, delete-orphan")
    message_drafts: Mapped[list[MessageDraft]] = relationship(back_populates="company", cascade="all, delete-orphan")
    contact_history: Mapped[list[ContactHistory]] = relationship(back_populates="company", cascade="all, delete-orphan")
    suppressions: Mapped[list[SuppressionList]] = relationship(back_populates="company", cascade="all, delete-orphan")


class WebsiteAudit(TimestampMixin, Base):
    __tablename__ = "website_audits"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    website_url: Mapped[str] = mapped_column(String(500), nullable=False)
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    has_ssl: Mapped[bool] = mapped_column(default=False, nullable=False)
    is_mobile_friendly: Mapped[bool] = mapped_column(default=False, nullable=False)
    page_title: Mapped[str | None] = mapped_column(Text, nullable=True)
    meta_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    h1: Mapped[str | None] = mapped_column(Text, nullable=True)
    load_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    has_contacts: Mapped[bool] = mapped_column(default=False, nullable=False)
    has_messengers: Mapped[bool] = mapped_column(default=False, nullable=False)
    has_order_button: Mapped[bool] = mapped_column(default=False, nullable=False)
    has_analytics_detected: Mapped[bool] = mapped_column(default=False, nullable=False)
    cms_detected: Mapped[str | None] = mapped_column(String(255), nullable=True)
    problems_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    company: Mapped[Company] = relationship(back_populates="audits")


class LeadScore(TimestampMixin, Base):
    __tablename__ = "lead_scores"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[LeadPriority] = mapped_column(Enum(LeadPriority, values_callable=enum_values), nullable=False)

    company: Mapped[Company] = relationship(back_populates="lead_scores")


class MessageDraft(TimestampMixin, Base):
    __tablename__ = "message_drafts"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    channel: Mapped[MessageChannel] = mapped_column(Enum(MessageChannel, values_callable=enum_values), nullable=False)
    subject: Mapped[str | None] = mapped_column(String(255), nullable=True)
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[MessageStatus] = mapped_column(
        Enum(MessageStatus, values_callable=enum_values),
        default=MessageStatus.DRAFT,
        nullable=False,
    )
    generated_by: Mapped[str] = mapped_column(String(50), default="template", nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    company: Mapped[Company] = relationship(back_populates="message_drafts")
    history: Mapped[list[ContactHistory]] = relationship(back_populates="message_draft")


class ContactHistory(TimestampMixin, Base):
    __tablename__ = "contact_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    channel: Mapped[str] = mapped_column(String(50), nullable=False)
    message_draft_id: Mapped[int | None] = mapped_column(ForeignKey("message_drafts.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    response_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    company: Mapped[Company] = relationship(back_populates="contact_history")
    message_draft: Mapped[MessageDraft | None] = relationship(back_populates="history")


class SuppressionList(TimestampMixin, Base):
    __tablename__ = "suppression_list"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    contact: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)

    company: Mapped[Company] = relationship(back_populates="suppressions")
