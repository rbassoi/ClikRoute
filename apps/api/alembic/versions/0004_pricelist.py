"""intelligent pricelist generation (margin policies + prefix regions)

Revision ID: 0004_pricelist
Revises: 0003_routing_tables
Create Date: 2026-07-03

Adiciona `margin_policies` (margem global com overrides por pais/regiao/prefixo, o mais
especifico vence) e `prefix_regions` (tabela leve de apoio para resolver pais/regiao a partir de
um prefixo - seed ilustrativo, nao e uma base E.164 completa).
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_pricelist"
down_revision = "0003_routing_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "margin_policies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("scope_level", sa.Text(), nullable=False),
        sa.Column("scope_value", sa.Text(), nullable=True),
        sa.Column("margin_type", sa.Text(), nullable=False),
        sa.Column("margin_value", sa.Numeric(10, 4), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
        sa.UniqueConstraint("account_id", "scope_level", "scope_value", name="unique_policy_scope"),
    )

    op.create_table(
        "prefix_regions",
        sa.Column("prefix", sa.Text(), primary_key=True),
        sa.Column("country", sa.Text(), nullable=False),
        sa.Column("region", sa.Text(), nullable=True),
    )

    # Seed ilustrativo (DDDs brasileiros comuns) -- documentado como extensivel, nao exaustivo.
    op.execute(
        """
        insert into prefix_regions (prefix, country, region) values
            ('11', 'BR', 'SP-Capital'),
            ('21', 'BR', 'RJ'),
            ('31', 'BR', 'MG'),
            ('41', 'BR', 'PR'),
            ('51', 'BR', 'RS'),
            ('61', 'BR', 'DF'),
            ('71', 'BR', 'BA')
        on conflict (prefix) do nothing;
        """
    )


def downgrade() -> None:
    op.drop_table("prefix_regions")
    op.drop_table("margin_policies")
