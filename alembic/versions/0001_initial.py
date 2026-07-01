from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    company_source = sa.Enum("yandex_maps", "twogis", "manual", name="companysource")
    priority = sa.Enum("low", "medium", "high", name="leadpriority")
    channel = sa.Enum("email", "telegram", name="messagechannel")
    message_status = sa.Enum("draft", "approved", "sent", "failed", "skipped", name="messagestatus")

    company_source.create(op.get_bind(), checkfirst=True)
    priority.create(op.get_bind(), checkfirst=True)
    channel.create(op.get_bind(), checkfirst=True)
    message_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", company_source, nullable=False),
        sa.Column("source_external_id", sa.String(length=255), nullable=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=255), nullable=True),
        sa.Column("city", sa.String(length=255), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("phone", sa.String(length=100), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("telegram", sa.String(length=255), nullable=True),
        sa.Column("website_url", sa.String(length=500), nullable=True),
        sa.Column("rating", sa.Float(), nullable=True),
        sa.Column("reviews_count", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="new"),
        sa.Column("raw_source_payload_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_companies_source_external_id", "companies", ["source", "source_external_id"])
    op.create_index("ix_companies_phone", "companies", ["phone"])
    op.create_index("ix_companies_website_url", "companies", ["website_url"])

    op.create_table(
        "website_audits",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("website_url", sa.String(length=500), nullable=False),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("has_ssl", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_mobile_friendly", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("page_title", sa.Text(), nullable=True),
        sa.Column("meta_description", sa.Text(), nullable=True),
        sa.Column("h1", sa.Text(), nullable=True),
        sa.Column("load_time_ms", sa.Integer(), nullable=True),
        sa.Column("has_contacts", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("has_messengers", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("has_order_button", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("has_analytics_detected", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("cms_detected", sa.String(length=255), nullable=True),
        sa.Column("problems_json", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "lead_scores",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("priority", priority, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "message_drafts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel", channel, nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=True),
        sa.Column("message_text", sa.Text(), nullable=False),
        sa.Column("status", message_status, nullable=False, server_default="draft"),
        sa.Column("generated_by", sa.String(length=50), nullable=False, server_default="template"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "contact_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel", sa.String(length=50), nullable=False),
        sa.Column("message_draft_id", sa.Integer(), sa.ForeignKey("message_drafts.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("response_text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "suppression_list",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("contact", sa.String(length=255), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_suppression_company_contact", "suppression_list", ["company_id", "contact"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_suppression_company_contact", table_name="suppression_list")
    op.drop_table("suppression_list")
    op.drop_table("contact_history")
    op.drop_table("message_drafts")
    op.drop_table("lead_scores")
    op.drop_table("website_audits")
    op.drop_index("ix_companies_website_url", table_name="companies")
    op.drop_index("ix_companies_phone", table_name="companies")
    op.drop_index("ix_companies_source_external_id", table_name="companies")
    op.drop_table("companies")
    sa.Enum(name="messagestatus").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="messagechannel").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="leadpriority").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="companysource").drop(op.get_bind(), checkfirst=True)

