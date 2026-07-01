from __future__ import annotations

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.api import router as api_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.db.session import get_db
from app.models import Company, MessageDraft, SuppressionList
from app.models.enums import CompanySource, MessageChannel
from app.schemas.company import CompanyDTO
from app.services.audit import WebsiteAuditService
from app.services.dashboard import DashboardService
from app.services.message_generation import MessageGenerationService
from app.services.scoring import LeadScoringService
from app.services.search_service import CompanySearchService
from app.services.sending import SendingBlockedError, SendingService

configure_logging()

app = FastAPI(title="Koilof Lead Finder", version="0.1.0")
app.include_router(api_router)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    stats = DashboardService(db).stats()
    companies = db.execute(select(Company).order_by(desc(Company.created_at)).limit(8)).scalars().all()
    drafts = db.execute(select(MessageDraft).order_by(desc(MessageDraft.created_at)).limit(8)).scalars().all()
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {"stats": stats, "companies": companies, "drafts": drafts},
    )


@app.get("/ui/search", response_class=HTMLResponse)
def search_page(request: Request):
    return templates.TemplateResponse(request, "search.html")


@app.post("/ui/companies", response_class=HTMLResponse)
def create_company_from_form(
    name: str = Form(...),
    city: str = Form(""),
    category: str = Form(""),
    address: str = Form(""),
    phone: str = Form(""),
    email: str = Form(""),
    telegram: str = Form(""),
    website_url: str = Form(""),
    db: Session = Depends(get_db),
):
    dto = CompanyDTO(
        source=CompanySource.MANUAL,
        name=name,
        city=city,
        category=category,
        address=address,
        phone=phone,
        email=email,
        telegram=telegram,
        website_url=website_url,
        raw_source_payload_json={"source": "admin_form"},
    )
    company = CompanySearchService(db).manual_create(dto)
    return RedirectResponse(url=f"/ui/companies/{company.id}", status_code=303)


@app.get("/ui/companies", response_class=HTMLResponse)
def companies_page(request: Request, db: Session = Depends(get_db)):
    companies = db.execute(select(Company).order_by(desc(Company.created_at))).scalars().all()
    return templates.TemplateResponse(request, "companies.html", {"companies": companies})


@app.get("/ui/messages", response_class=HTMLResponse)
def messages_page(request: Request, db: Session = Depends(get_db)):
    drafts = db.execute(
        select(MessageDraft)
        .options(selectinload(MessageDraft.company))
        .order_by(desc(MessageDraft.created_at))
        .limit(200)
    ).scalars().all()
    return templates.TemplateResponse(
        request,
        "messages.html",
        {
            "drafts": drafts,
            "from_email": settings.smtp_from_email or "не настроено",
            "from_name": settings.smtp_from_name,
            "review_email": settings.outreach_review_email or "не настроено",
            "review_mode": settings.outreach_review_mode,
            "dry_run": settings.dry_run,
        },
    )


@app.get("/ui/companies/{company_id}", response_class=HTMLResponse)
def company_page(company_id: int, request: Request, db: Session = Depends(get_db)):
    company = db.execute(
        select(Company)
        .options(
            selectinload(Company.audits),
            selectinload(Company.lead_scores),
            selectinload(Company.message_drafts),
            selectinload(Company.contact_history),
            selectinload(Company.suppressions),
        )
        .where(Company.id == company_id)
    ).scalar_one()
    return templates.TemplateResponse(request, "company_detail.html", {"company": company})


@app.post("/ui/companies/{company_id}/audit")
def ui_audit_company(company_id: int, db: Session = Depends(get_db)):
    company = db.get(Company, company_id)
    if company:
        WebsiteAuditService(db).audit_company(company)
    return RedirectResponse(url=f"/ui/companies/{company_id}", status_code=303)


@app.post("/ui/companies/{company_id}/score")
def ui_score_company(company_id: int, db: Session = Depends(get_db)):
    company = db.execute(select(Company).options(selectinload(Company.audits)).where(Company.id == company_id)).scalar_one()
    LeadScoringService(db).score_company(company)
    return RedirectResponse(url=f"/ui/companies/{company_id}", status_code=303)


@app.post("/ui/companies/{company_id}/generate-message")
def ui_generate_message(company_id: int, channel: MessageChannel = Form(MessageChannel.EMAIL), db: Session = Depends(get_db)):
    company = db.execute(select(Company).options(selectinload(Company.audits)).where(Company.id == company_id)).scalar_one()
    MessageGenerationService(db).generate(company, channel=channel)
    return RedirectResponse(url=f"/ui/companies/{company_id}", status_code=303)


@app.post("/ui/messages/{message_id}/approve")
def ui_approve_message(message_id: int, db: Session = Depends(get_db)):
    draft = db.execute(select(MessageDraft).options(selectinload(MessageDraft.company)).where(MessageDraft.id == message_id)).scalar_one()
    SendingService(db).approve(draft)
    return RedirectResponse(url=f"/ui/companies/{draft.company_id}", status_code=303)


@app.post("/ui/messages/{message_id}/send")
def ui_send_message(message_id: int, db: Session = Depends(get_db)):
    draft = db.execute(select(MessageDraft).options(selectinload(MessageDraft.company)).where(MessageDraft.id == message_id)).scalar_one()
    try:
        SendingService(db).send(draft)
    except SendingBlockedError:
        pass
    return RedirectResponse(url=f"/ui/companies/{draft.company_id}", status_code=303)


@app.post("/ui/messages/{message_id}/edit")
def ui_edit_message(
    message_id: int,
    subject: str = Form(""),
    message_text: str = Form(...),
    db: Session = Depends(get_db),
):
    draft = db.get(MessageDraft, message_id)
    if draft:
        draft.subject = subject or None
        draft.message_text = message_text
        db.add(draft)
        db.commit()
        return RedirectResponse(url=f"/ui/companies/{draft.company_id}", status_code=303)
    return RedirectResponse(url="/ui/companies", status_code=303)


@app.post("/ui/companies/{company_id}/suppress")
def ui_suppress_company(company_id: int, reason: str = Form("manual opt-out"), db: Session = Depends(get_db)):
    company = db.get(Company, company_id)
    if company:
        company.status = "do_not_contact"
        db.add_all([company, SuppressionList(company_id=company.id, contact=None, reason=reason)])
        db.commit()
    return RedirectResponse(url=f"/ui/companies/{company_id}", status_code=303)
