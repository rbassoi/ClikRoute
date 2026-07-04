"""routing tables (LCR policy versioning)

Revision ID: 0003_routing_tables
Revises: 0002_fix_margin_report_types
Create Date: 2026-07-03

Adiciona `routing_tables`/`routing_rules` (politica de LCR versionada, inspirada no modulo
"Routing Tables" do MatchLCR: multiplas tabelas, ativacao por janela de tempo, clonagem).
Tambem adiciona `call_margin_logs.policy_carrier_id`, que registra qual carrier a politica ativa
designaria para a chamada, permitindo comparar contra o carrier realmente faturado.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_routing_tables"
down_revision = "0002_fix_margin_report_types"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "routing_tables",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'draft'")),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column(
            "cloned_from_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("routing_tables.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "activates_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
        sa.Column("deactivates_at", sa.DateTime(timezone=True), nullable=True),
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
    )

    op.create_table(
        "routing_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "routing_table_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("routing_tables.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("prefix", sa.Text(), nullable=False),
        sa.Column(
            "carrier_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("carriers.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("priority", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
    )
    op.create_index("idx_routing_rules_prefix", "routing_rules", ["prefix"])
    op.create_index("idx_routing_rules_table", "routing_rules", ["routing_table_id"])

    op.add_column(
        "call_margin_logs",
        sa.Column(
            "policy_carrier_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("carriers.id", ondelete="SET NULL"), nullable=True
        ),
    )


def downgrade() -> None:
    op.drop_column("call_margin_logs", "policy_carrier_id")
    op.drop_index("idx_routing_rules_table", table_name="routing_rules")
    op.drop_index("idx_routing_rules_prefix", table_name="routing_rules")
    op.drop_table("routing_rules")
    op.drop_table("routing_tables")
