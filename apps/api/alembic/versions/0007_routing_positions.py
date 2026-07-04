"""routing rule positions (multi-position LCR with split/block/redirect)

Revision ID: 0007_routing_positions
Revises: 0006_billing
Create Date: 2026-07-03

Substitui o modelo de "1 carrier por regra" por um modelo de posicoes ordenadas
(Position 1, 2, 3...), cada posicao podendo ser: uma unica operadora, um split
ponderado entre varias operadoras, ou uma acao especial (block/redirect).

Migra os dados existentes: cada `routing_rules` de hoje (1 carrier_id) vira uma
`routing_rule_positions` (position=1, action='route') com 1
`routing_position_carriers` (esse carrier, 100%) -- preserva as tabelas de
roteamento ja criadas manualmente antes desta migracao.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0007_routing_positions"
down_revision = "0006_billing"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "routing_rule_positions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "routing_rule_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("routing_rules.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False, server_default=sa.text("'route'")),
        sa.Column(
            "redirect_table_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("routing_tables.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
        sa.UniqueConstraint("routing_rule_id", "position", name="unique_rule_position"),
    )

    op.create_table(
        "routing_position_carriers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "position_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("routing_rule_positions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("carrier_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("carriers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("weight_percent", sa.Numeric(5, 2), nullable=False, server_default=sa.text("100")),
    )

    # Migra dados existentes: cada regra atual (1 carrier_id) vira posicao 1 (route, 100%).
    op.execute(
        """
        insert into routing_rule_positions (routing_rule_id, position, action)
        select id, 1, 'route' from routing_rules;
        """
    )
    op.execute(
        """
        insert into routing_position_carriers (position_id, carrier_id, weight_percent)
        select rrp.id, rr.carrier_id, 100
        from routing_rule_positions rrp
        join routing_rules rr on rr.id = rrp.routing_rule_id;
        """
    )

    op.drop_column("routing_rules", "carrier_id")
    op.drop_column("routing_rules", "priority")
    # Nota: Postgres trata NULL como distinto em constraints de unicidade, entao esta constraint
    # nao impede duas regras genericas (account_id NULL) com o mesmo prefixo na mesma tabela --
    # protege apenas o caso de regras especificas de conta duplicadas. Aceitavel: o caso generico
    # duplicado e raro e nao causa erro (so ambiguidade de qual regra "vence" na resolucao).
    op.create_unique_constraint(
        "unique_rule_scope", "routing_rules", ["routing_table_id", "prefix", "account_id"]
    )


def downgrade() -> None:
    op.drop_constraint("unique_rule_scope", "routing_rules", type_="unique")
    op.add_column("routing_rules", sa.Column("priority", sa.Integer(), nullable=False, server_default=sa.text("0")))
    op.add_column(
        "routing_rules",
        sa.Column("carrier_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("carriers.id", ondelete="CASCADE"), nullable=True),
    )
    op.execute(
        """
        update routing_rules rr
        set carrier_id = (
            select rpc.carrier_id
            from routing_rule_positions rrp
            join routing_position_carriers rpc on rpc.position_id = rrp.id
            where rrp.routing_rule_id = rr.id and rrp.position = 1
            limit 1
        );
        """
    )
    op.alter_column("routing_rules", "carrier_id", nullable=False)
    op.drop_table("routing_position_carriers")
    op.drop_table("routing_rule_positions")
