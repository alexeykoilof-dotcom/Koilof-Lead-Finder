from __future__ import annotations

import argparse
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Company, MessageDraft
from app.models.enums import MessageChannel
from app.services.audit import WebsiteAuditService
from app.services.message_generation import MessageGenerationService
from app.services.scoring import LeadScoringService
from app.services.search_providers import ManualImportProvider, TwoGisSearchProvider, YandexMapsSearchProvider
from app.services.search_service import CompanySearchService
from app.services.sending import SendingService


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db", help="Create tables without Alembic, useful for local smoke tests.")

    search = sub.add_parser("search")
    search.add_argument("--city", required=True)
    search.add_argument("--category", default=None)
    search.add_argument("--query", default=None)
    search.add_argument("--source", choices=["2gis", "twogis", "yandex", "yandex_maps", "both"], default="2gis")
    search.add_argument("--limit", type=int, default=50)

    import_csv = sub.add_parser("import-csv")
    import_csv.add_argument("--path", required=True)
    import_csv.add_argument("--city", default=None)
    import_csv.add_argument("--category", default=None)

    audit = sub.add_parser("audit")
    audit.add_argument("--company-id", type=int, required=True)

    score = sub.add_parser("score")
    score.add_argument("--company-id", type=int, required=True)

    generate = sub.add_parser("generate-message")
    generate.add_argument("--company-id", type=int, required=True)
    generate.add_argument("--channel", choices=["email", "telegram"], default="email")

    approve = sub.add_parser("approve")
    approve.add_argument("--message-id", type=int, required=True)

    send_approved = sub.add_parser("send-approved")
    send_approved.add_argument("--limit", type=int, default=10)

    args = parser.parse_args()

    if args.command == "init-db":
        Base.metadata.create_all(bind=engine)
        print("created tables")
        return

    with SessionLocal() as db:
        if args.command == "search":
            providers = []
            source = args.source
            if source in {"2gis", "twogis", "both"}:
                providers.append(TwoGisSearchProvider(settings.twogis_api_key))
            if source in {"yandex", "yandex_maps", "both"}:
                providers.append(YandexMapsSearchProvider(settings.yandex_maps_api_key))
            found = []
            for provider in providers:
                found.extend(provider.search_companies(args.city, args.category, args.query, args.limit))
            saved = CompanySearchService(db).save_companies(found)
            print(json.dumps({"saved": len(saved), "ids": [company.id for company in saved]}, ensure_ascii=False))

        elif args.command == "import-csv":
            found = ManualImportProvider().from_csv(Path(args.path), default_city=args.city, default_category=args.category)
            saved = CompanySearchService(db).save_companies(found)
            print(json.dumps({"imported": len(saved), "ids": [company.id for company in saved]}, ensure_ascii=False))

        elif args.command == "audit":
            company = require_company(db, args.company_id)
            audit_result = WebsiteAuditService(db).audit_company(company)
            print(json.dumps({"audit_id": audit_result.id, "score": audit_result.score, "problems": audit_result.problems_json}, ensure_ascii=False))

        elif args.command == "score":
            company = require_company_with_relations(db, args.company_id)
            score_result = LeadScoringService(db).score_company(company)
            print(json.dumps({"score_id": score_result.id, "score": score_result.score, "priority": score_result.priority.value}, ensure_ascii=False))

        elif args.command == "generate-message":
            company = require_company_with_relations(db, args.company_id)
            draft = MessageGenerationService(db).generate(company, channel=MessageChannel(args.channel))
            print(json.dumps({"message_id": draft.id, "status": draft.status.value, "subject": draft.subject}, ensure_ascii=False))

        elif args.command == "approve":
            draft = require_message(db, args.message_id)
            approved = SendingService(db).approve(draft)
            print(json.dumps({"message_id": approved.id, "status": approved.status.value}, ensure_ascii=False))

        elif args.command == "send-approved":
            sent = SendingService(db).send_approved_batch(args.limit)
            print(json.dumps({"processed": len(sent), "ids": [draft.id for draft in sent]}, ensure_ascii=False))


def require_company(db, company_id: int) -> Company:
    company = db.get(Company, company_id)
    if not company:
        raise SystemExit(f"company {company_id} not found")
    return company


def require_company_with_relations(db, company_id: int) -> Company:
    company = db.execute(
        select(Company).options(selectinload(Company.audits), selectinload(Company.message_drafts)).where(Company.id == company_id)
    ).scalar_one_or_none()
    if not company:
        raise SystemExit(f"company {company_id} not found")
    return company


def require_message(db, message_id: int) -> MessageDraft:
    draft = db.execute(
        select(MessageDraft).options(selectinload(MessageDraft.company)).where(MessageDraft.id == message_id)
    ).scalar_one_or_none()
    if not draft:
        raise SystemExit(f"message {message_id} not found")
    return draft


if __name__ == "__main__":
    main()

