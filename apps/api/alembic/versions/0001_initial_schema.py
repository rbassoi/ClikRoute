"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-07-03

Schema base extraido de Projeto.md, com 4 ajustes necessarios para rodar em
Postgres vanilla em Docker (sem Supabase) e cobrir os casos de uso descritos:
1. `pgcrypto` precisa ser habilitada explicitamente para gen_random_uuid().
2. Function `get_telecom_margin_report(from, to, account_id)` parametrizada
   por periodo, complementando a view `view_daily_telecom_margin` (que so
   cobre "hoje" e nao serve para CSVs retroativos).
3. Colunas extras em `call_margin_logs` (best_possible_carrier_id,
   best_possible_cost, is_route_deviation) para deteccao de desvio de rota.
4. Tabelas de suporte `users` e `upload_batches`, e colunas de webhook em
   `carriers`, necessarias para auth JWT e rastreio de upload assincrono.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("create extension if not exists pgcrypto;")

    op.create_table(
        "carriers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("tech_identifier", sa.Text(), nullable=False, unique=True),
        sa.Column("webhook_secret", sa.Text(), nullable=True),
        sa.Column("webhook_enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
    )

    op.create_table(
        "carrier_tariffs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "carrier_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("carriers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("prefix", sa.Text(), nullable=False),
        sa.Column("rate_per_minute", sa.Numeric(10, 4), nullable=False),
        sa.Column("billing_increment", sa.Text(), nullable=False, server_default=sa.text("'60/6'")),
        sa.Column("time_band", postgresql.JSONB(), server_default=sa.text("'{\"type\": \"flat\"}'::jsonb")),
        sa.Column("effective_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("effective_to", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint(
            "carrier_id", "prefix", "effective_from", name="unique_carrier_prefix_window"
        ),
    )

    op.create_table(
        "selling_rates",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("destination_prefix", sa.Text(), nullable=False),
        sa.Column("price_per_minute", sa.Numeric(10, 4), nullable=False),
        sa.Column("billing_increment", sa.Text(), nullable=False, server_default=sa.text("'60/6'")),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
        sa.UniqueConstraint("account_id", "destination_prefix", name="unique_account_prefix"),
    )

    op.create_table(
        "call_margin_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("call_id", sa.Text(), nullable=False, unique=True),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "carrier_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("carriers.id", ondelete="SET NULL"), nullable=True
        ),
        sa.Column("destination_number", sa.Text(), nullable=False),
        sa.Column("was_ported", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("original_carrier", sa.Text(), nullable=True),
        sa.Column("current_carrier", sa.Text(), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=False),
        sa.Column("estimated_cost", sa.Numeric(10, 4), nullable=False),
        sa.Column("estimated_revenue", sa.Numeric(10, 4), nullable=False),
        sa.Column("net_margin", sa.Numeric(10, 4), nullable=False),
        sa.Column(
            "best_possible_carrier_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("carriers.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("best_possible_cost", sa.Numeric(10, 4), nullable=True),
        sa.Column("is_route_deviation", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "processed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
    )

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("hashed_password", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False, server_default=sa.text("'admin'")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
    )

    op.create_table(
        "upload_batches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("type", sa.Text(), nullable=False),
        sa.Column("filename", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default=sa.text("'queued'")),
        sa.Column("total_rows", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("ok_rows", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("error_rows", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("error_log", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("timezone('utc'::text, now())"),
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
    )

    # Indices de performance (secao 3 do Projeto.md)
    op.create_index("idx_carrier_tariffs_prefix", "carrier_tariffs", ["prefix"])
    op.create_index("idx_selling_rates_prefix", "selling_rates", ["account_id", "destination_prefix"])
    op.create_index("idx_call_logs_processed", "call_margin_logs", [sa.text("processed_at desc")])
    op.create_index("idx_call_logs_margin", "call_margin_logs", ["net_margin"])

    # View original do doc (atalho "hoje" para um card de dashboard)
    op.execute(
        """
        create or replace view view_daily_telecom_margin as
        select
            count(id) as total_calls,
            sum(duration_seconds) / 60 as total_minutes,
            sum(estimated_revenue) as gross_revenue,
            sum(estimated_cost) as total_cost,
            sum(net_margin) as net_profit,
            case
                when sum(estimated_revenue) > 0 then (sum(net_margin) / sum(estimated_revenue)) * 100
                else 0
            end as margin_percentage
        from call_margin_logs
        where processed_at >= date_trunc('day', now());
        """
    )

    # Function original do doc: longest-prefix-match para tarifa de custo
    op.execute(
        """
        create or replace function find_best_carrier_tariff(p_carrier_id uuid, p_number text)
        returns table (tariff_id uuid, rate numeric) as $$
        begin
            return query
            select id, rate_per_minute
            from carrier_tariffs
            where carrier_id = p_carrier_id
              and p_number like prefix || '%'
            order by length(prefix) desc
            limit 1;
        end;
        $$ language plpgsql;
        """
    )

    # Espelha find_best_carrier_tariff para a tabela selling_rates
    op.execute(
        """
        create or replace function find_best_selling_rate(p_account_id uuid, p_number text)
        returns table (rate_id uuid, price numeric) as $$
        begin
            return query
            select id, price_per_minute
            from selling_rates
            where account_id = p_account_id
              and p_number like destination_prefix || '%'
            order by length(destination_prefix) desc
            limit 1;
        end;
        $$ language plpgsql;
        """
    )

    # Relatorio parametrizado por periodo (necessario para CSVs retroativos,
    # ja que view_daily_telecom_margin so cobre "hoje")
    op.execute(
        """
        create or replace function get_telecom_margin_report(
            p_from timestamptz,
            p_to timestamptz,
            p_account_id uuid default null
        )
        returns table (
            total_calls bigint,
            total_minutes numeric,
            gross_revenue numeric,
            total_cost numeric,
            net_profit numeric,
            margin_percentage numeric
        ) as $$
        begin
            return query
            select
                count(id) as total_calls,
                sum(duration_seconds) / 60 as total_minutes,
                sum(estimated_revenue) as gross_revenue,
                sum(estimated_cost) as total_cost,
                sum(net_margin) as net_profit,
                case
                    when sum(estimated_revenue) > 0 then (sum(net_margin) / sum(estimated_revenue)) * 100
                    else 0
                end as margin_percentage
            from call_margin_logs
            where processed_at >= p_from
              and processed_at < p_to
              and (p_account_id is null or account_id = p_account_id);
        end;
        $$ language plpgsql;
        """
    )


def downgrade() -> None:
    op.execute("drop function if exists get_telecom_margin_report(timestamptz, timestamptz, uuid);")
    op.execute("drop function if exists find_best_selling_rate(uuid, text);")
    op.execute("drop function if exists find_best_carrier_tariff(uuid, text);")
    op.execute("drop view if exists view_daily_telecom_margin;")
    op.drop_index("idx_call_logs_margin", table_name="call_margin_logs")
    op.drop_index("idx_call_logs_processed", table_name="call_margin_logs")
    op.drop_index("idx_selling_rates_prefix", table_name="selling_rates")
    op.drop_index("idx_carrier_tariffs_prefix", table_name="carrier_tariffs")
    op.drop_table("upload_batches")
    op.drop_table("users")
    op.drop_table("call_margin_logs")
    op.drop_table("selling_rates")
    op.drop_table("carrier_tariffs")
    op.drop_table("carriers")
