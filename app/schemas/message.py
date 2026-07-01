from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import MessageChannel, MessageStatus


class GenerateMessageRequest(BaseModel):
    channel: MessageChannel = MessageChannel.EMAIL


class MessageUpdate(BaseModel):
    subject: str | None = None
    message_text: str | None = None
    status: MessageStatus | None = None


class MessageRead(BaseModel):
    id: int
    company_id: int
    channel: MessageChannel
    subject: str | None
    message_text: str
    status: MessageStatus
    generated_by: str
    created_at: datetime
    approved_at: datetime | None
    sent_at: datetime | None

    model_config = ConfigDict(from_attributes=True)

