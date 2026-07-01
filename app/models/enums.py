from __future__ import annotations

from enum import StrEnum


class CompanySource(StrEnum):
    YANDEX_MAPS = "yandex_maps"
    TWOGIS = "twogis"
    MANUAL = "manual"


class LeadPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class MessageChannel(StrEnum):
    EMAIL = "email"
    TELEGRAM = "telegram"


class MessageStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    SENT = "sent"
    FAILED = "failed"
    SKIPPED = "skipped"

