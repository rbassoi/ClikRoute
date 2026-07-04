"""billing portal (accounts + carrier balances/limits)

Revision ID: 0006_billing
Revises: 0005_cdr_insights
Create Date: 2026-07-03

Adiciona `accounts` (nome real para o `account_id` ate entao "solto" em selling_rates/
call_margin_logs) com saldo/limite/modelo de cobranca, e as mesmas colunas em `carriers` (lado de
compra). Nao adiciona FK retroativa de account_id -> accounts para nao quebrar dados existentes
que usam uuids arbitrarios sem uma linha correspondente em accounts.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0006_billing"
down_revision = "0005_cdr_insights"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("billing_model", sa.Text(), nullable=False, server_default=sa.text("'postpaid'")),
        sa.Column("balance", sa.Numeric(12, 4), nullable=False, server_default=sa.text("0")),
        sa.Column("credit_limit", sa.Numeric(12, 4), nullable=True),
        sa.Column("currency", sa.Text(), nullable=False, server_default=sa.text("'BRL'")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
    )

    op.add_column("carriers", sa.Column("billing_model", sa.Text(), nullable=False, server_default=sa.text("'postpaid'")))
    op.add_column("carriers", sa.Column("balance", sa.Numeric(12, 4), nullable=False, server_default=sa.text("0")))
    op.add_column("carriers", sa.Column("credit_limit", sa.Numeric(12, 4), nullable=True))
    op.add_column("carriers", sa.Column("currency", sa.Text(), nullable=False, server_default=sa.text("'BRL'")))


def downgrade() -> None:
    op.drop_column("carriers", "currency")
    op.drop_column("carriers", "credit_limit")
    op.drop_column("carriers", "balance")
    op.drop_column("carriers", "billing_model")
    op.drop_table("accounts")
