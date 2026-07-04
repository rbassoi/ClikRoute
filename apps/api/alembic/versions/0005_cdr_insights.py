"""detailed CDR insights (resolved region + applied per-minute rates)

Revision ID: 0005_cdr_insights
Revises: 0004_pricelist
Create Date: 2026-07-03

Persiste, por chamada, a regiao resolvida e as taxas por minuto realmente aplicadas (custo e
venda) -- hoje so temos o total (`estimated_cost`/`estimated_revenue`), nao a taxa unitaria.
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_cdr_insights"
down_revision = "0004_pricelist"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("call_margin_logs", sa.Column("resolved_region", sa.Text(), nullable=True))
    op.add_column("call_margin_logs", sa.Column("applied_cost_rate", sa.Numeric(10, 4), nullable=True))
    op.add_column("call_margin_logs", sa.Column("applied_sell_rate", sa.Numeric(10, 4), nullable=True))


def downgrade() -> None:
    op.drop_column("call_margin_logs", "applied_sell_rate")
    op.drop_column("call_margin_logs", "applied_cost_rate")
    op.drop_column("call_margin_logs", "resolved_region")
