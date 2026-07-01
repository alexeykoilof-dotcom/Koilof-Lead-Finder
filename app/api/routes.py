from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.db.session import get_db
from app.models import Company, MessageDraft, SuppressionList
from app.models.enums import MessageChannel
from app.schemas.audit import WebsiteAuditRead
from app.schemas.company import CompanyCreate, CompanyRead, SearchRequest, SuppressRequest
from app.schemas.message import GenerateMessageRequest, MessageRead, MessageUpdate
from app.schemas.stats import DashboardStats
from app.services.audit import WebsiteAuditService
from app.services.dashboard import DashboardService
from app.services.message_generation import MessageGenerationService
from app.services.scoring import LeadScoringService
from app.services.search_providers import TwoGisSearchProvider, YandexMapsSearchProvider
from app.services.search_service import CompanySearchService
from app.services.sending import SendingBlockedError, SendingService

router = APIRouter()


@router.post("/search", response_model=list[CompanyRead])
def search_companies(payload: SearchRequest, db: Session = Depends(get_db)) -> list[Company]:
    providers = []
    source = payload.source.lower()
    if source in {"2gis", "twogis", "both"}:
        providers.append(TwoGisSearchProvider(settings.twogis_api_key))
    if source in {"yandex", "yandex_maps", "both"}:
        providers.append(YandexMapsSearchProvider(settings.yandex_maps_api_key))

    found = []
    for provider in providers:
        found.extend(provider.search_companies(payload.city, payload.category, payload.query, payload.limit))
    if source == "manual":
        found = []

    saved = CompanySearchService(db).save_companies(found)
    return saved


@router.post("/companies", response_model=CompanyRead)
def create_company(payload: CompanyCreate, db: Session = Depends(get_db)) -> Company:
    return CompanySearchService(db).manual_create(payload)


@router.get("/companies", response_model=list[CompanyRead])
def list_companies(limit: int = 100, offset: int = 0, db: Session = Depends(get_db)) -> list[Company]:
    return list(db.execute(select(Company).order_by(desc(Company.created_at)).offset(offset).limit(limit)).scalars())


@router.get("/companies/{company_id}", response_model=CompanyRead)
def get_company(company_id: int, db: Session = Depends(get_db)) -> Company:
    return require_company(db, company_id)


@router.post("/companies/{company_id}/audit", response_model=WebsiteAuditRead)
def audit_company(company_id: int, db: Session = Depends(get_db)):
    company = require_company(db, company_id)
    return WebsiteAuditService(db).audit_company(company)


@router.post("/companies/{company_id}/score")
def score_company(company_id: int, db: Session = Depends(get_db)):
    company = require_company_with_relations(db, company_id)
    score = LeadScoringService(db).score_company(company)
    return {"id": score.id, "score": score.score, "priority": score.priority, "reason": score.reason}


@router.post("/companies/{company_id}/generate-message", response_model=MessageRead)
def generate_message(company_id: int, payload: GenerateMessageRequest, db: Session = Depends(get_db)) -> MessageDraft:
    company = require_company_with_relations(db, company_id)
    return MessageGenerationService(db).generate(company, channel=payload.channel)


@router.patch("/messages/{message_id}", response_model=MessageRead)
def update_message(message_id: int, payload: MessageUpdate, db: Session = Depends(get_db)) -> MessageDraft:
    draft = require_message(db, message_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(draft, field, value)
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft


@router.post("/messages/{message_id}/approve", response_model=MessageRead)
def approve_message(message_id: int, db: Session = Depends(get_db)) -> MessageDraft:
    draft = require_message(db, message_id)
    try:
        return SendingService(db).approve(draft)
    except SendingBlockedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/messages/{message_id}/send", response_model=MessageRead)
def send_message(message_id: int, db: Session = Depends(get_db)) -> MessageDraft:
    draft = require_message(db, message_id)
    try:
        return SendingService(db).send(draft)
    except SendingBlockedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/companies/{company_id}/suppress")
def suppress_company(company_id: int, payload: SuppressRequest, db: Session = Depends(get_db)):
    company = require_company(db, company_id)
    suppression = SuppressionList(company_id=company.id, contact=payload.contact, reason=payload.reason)
    company.status = "do_not_contact"
    db.add_all([suppression, company])
    db.commit()
    return {"status": "suppressed", "company_id": company.id}


@router.get("/dashboard/stats", response_model=DashboardStats)
def dashboard_stats(db: Session = Depends(get_db)) -> DashboardStats:
    return DashboardService(db).stats()


def require_company(db: Session, company_id: int) -> Company:
    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(status_code=404, detail="company not found")
    return company


def require_company_with_relations(db: Session, company_id: int) -> Company:
    company = db.execute(
        select(Company)
        .options(selectinload(Company.audits), selectinload(Company.message_drafts))
        .where(Company.id == company_id)
    ).scalar_one_or_none()
    if not company:
        raise HTTPException(status_code=404, detail="company not found")
    return company


def require_message(db: Session, message_id: int) -> MessageDraft:
    draft = db.execute(
        select(MessageDraft).options(selectinload(MessageDraft.company)).where(MessageDraft.id == message_id)
    ).scalar_one_or_none()
    if not draft:
        raise HTTPException(status_code=404, detail="message not found")
    return draft

