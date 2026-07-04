"""carrier enrichment: rich profile + multi-currency accounts + agreements

Revision ID: 0008_carrier_enrichment
Revises: 0007_routing_positions
Create Date: 2026-07-03

Adiciona campos de perfil na operadora (pais, regiao, cliente confiavel, trafego
in/out permitido, empresa contratante, teste, credibilidade, auto-cadastro) e
substitui o modelo de "1 saldo/moeda por operadora" por `carrier_accounts` (N
contas por operadora, uma por moeda, cada uma com seus proprios limiares de
alerta). Adiciona `carrier_agreements` (contratos com vigencia e links de
documento).

Nota de escopo: o engine de CDR/tarifacao nao tem dimensao de moeda em lugar
nenhum, entao a atualizacao automatica de saldo apos processar um CDR continua
debitando so a conta `is_default=true` da operadora -- as demais contas/moedas
sao bookkeeping administrativo, nao atualizadas automaticamente.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0008_carrier_enrichment"
down_revision = "0007_routing_positions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("carriers", sa.Column("country", sa.Text(), nullable=True))
    op.add_column("carriers", sa.Column("region", sa.Text(), nullable=True))
    op.add_column("carriers", sa.Column("address", sa.Text(), nullable=True))
    op.add_column("carriers", sa.Column("comments", sa.Text(), nullable=True))
    op.add_column("carriers", sa.Column("contract_company", sa.Text(), nullable=True))
    op.add_column("carriers", sa.Column("credibility", sa.Numeric(5, 2), nullable=True))
    op.add_column(
        "carriers", sa.Column("is_trusted_customer", sa.Boolean(), nullable=False, server_default=sa.text("false"))
    )
    op.add_column(
        "carriers", sa.Column("inbound_traffic_allowed", sa.Boolean(), nullable=False, server_default=sa.text("true"))
    )
    op.add_column(
        "carriers", sa.Column("outbound_traffic_allowed", sa.Boolean(), nullable=False, server_default=sa.text("true"))
    )
    op.add_column("carriers", sa.Column("is_test", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column(
        "carriers", sa.Column("self_signed_up", sa.Boolean(), nullable=False, server_default=sa.text("false"))
    )

    op.create_table(
        "carrier_accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("carrier_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("carriers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("balance", sa.Numeric(14, 4), nullable=False, server_default=sa.text("0")),
        sa.Column("balance_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("credit_limit", sa.Numeric(14, 4), nullable=True),
        sa.Column("billing_model", sa.Text(), nullable=False, server_default=sa.text("'postpaid'")),
        sa.Column("manager", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("send_balance_alerts", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("credit_threshold_1", sa.Numeric(5, 2), nullable=True),
        sa.Column("credit_threshold_2", sa.Numeric(5, 2), nullable=True),
        sa.Column("credit_threshold_3", sa.Numeric(5, 2), nullable=True),
        sa.Column("credit_threshold_4", sa.Numeric(5, 2), nullable=True),
        sa.Column("credit_threshold_5", sa.Numeric(5, 2), nullable=True),
        sa.Column("balance_threshold_1", sa.Numeric(14, 4), nullable=True),
        sa.Column("balance_threshold_2", sa.Numeric(14, 4), nullable=True),
        sa.Column("balance_threshold_3", sa.Numeric(14, 4), nullable=True),
        sa.Column("balance_threshold_4", sa.Numeric(14, 4), nullable=True),
        sa.Column("balance_threshold_5", sa.Numeric(14, 4), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
        sa.UniqueConstraint("carrier_id", "currency", name="unique_carrier_currency"),
    )

    op.create_table(
        "carrier_agreements",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("carrier_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("carriers.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "carrier_account_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("carrier_accounts.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("agreement_code", sa.Text(), nullable=True),
        sa.Column("company_registered_name", sa.Text(), nullable=True),
        sa.Column("incoming", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("outgoing", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attachment_link", sa.Text(), nullable=True),
        sa.Column("document_link", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
    )

    # Migra dados existentes: cada operadora ganha 1 conta default preservando seu saldo atual.
    op.execute(
        """
        insert into carrier_accounts (carrier_id, currency, balance, credit_limit, billing_model, is_default)
        select id, currency, balance, credit_limit, billing_model, true
        from carriers;
        """
    )

    op.drop_column("carriers", "balance")
    op.drop_column("carriers", "credit_limit")
    op.drop_column("carriers", "currency")
    op.drop_column("carriers", "billing_model")


def downgrade() -> None:
    op.add_column("carriers", sa.Column("billing_model", sa.Text(), nullable=False, server_default=sa.text("'postpaid'")))
    op.add_column("carriers", sa.Column("currency", sa.Text(), nullable=False, server_default=sa.text("'BRL'")))
    op.add_column("carriers", sa.Column("credit_limit", sa.Numeric(12, 4), nullable=True))
    op.add_column("carriers", sa.Column("balance", sa.Numeric(12, 4), nullable=False, server_default=sa.text("0")))
    op.execute(
        """
        update carriers c
        set balance = ca.balance, credit_limit = ca.credit_limit, currency = ca.currency, billing_model = ca.billing_model
        from carrier_accounts ca
        where ca.carrier_id = c.id and ca.is_default = true;
        """
    )

    op.drop_table("carrier_agreements")
    op.drop_table("carrier_accounts")

    op.drop_column("carriers", "self_signed_up")
    op.drop_column("carriers", "is_test")
    op.drop_column("carriers", "outbound_traffic_allowed")
    op.drop_column("carriers", "inbound_traffic_allowed")
    op.drop_column("carriers", "is_trusted_customer")
    op.drop_column("carriers", "credibility")
    op.drop_column("carriers", "contract_company")
    op.drop_column("carriers", "comments")
    op.drop_column("carriers", "address")
    op.drop_column("carriers", "region")
    op.drop_column("carriers", "country")
