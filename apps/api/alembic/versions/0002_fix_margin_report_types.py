"""fix get_telecom_margin_report column type mismatch

Revision ID: 0002_fix_margin_report_types
Revises: 0001_initial_schema
Create Date: 2026-07-03

`sum(duration_seconds) / 60` with an integer duration_seconds column and
integer literal divisor returns bigint (integer division) in Postgres.
The function declares total_minutes as numeric in its RETURNS TABLE, and
PL/pgSQL's RETURN QUERY requires an exact type match (no implicit
bigint->numeric cast), which raised:
"structure of query does not match function result type: Returned type
bigint does not match expected type numeric in column 2".
Fix: cast duration_seconds to numeric before dividing.
"""
from alembic import op

revision = "0002_fix_margin_report_types"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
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
                sum(duration_seconds)::numeric / 60 as total_minutes,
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
