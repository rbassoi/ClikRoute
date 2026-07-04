import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.db import get_db
from app.core.security import get_current_user_email
from app.models.routing_table import RoutingPositionCarrier, RoutingRule, RoutingRulePosition, RoutingTable
from app.schemas.routing import (
    PatternSuggestion,
    RoutingRuleCreate,
    RoutingRuleResponse,
    RoutingTableCreate,
    RoutingTableDetail,
    RoutingTableResponse,
)
from app.services.routing_patterns import suggest_by_duration, suggest_lowest_cost

router = APIRouter(prefix="/routing-tables", tags=["routing"], dependencies=[Depends(get_current_user_email)])

_RULE_LOAD_OPTIONS = selectinload(RoutingRule.positions).selectinload(RoutingRulePosition.carriers)


@router.post("", response_model=RoutingTableResponse, status_code=201)
async def create_routing_table(payload: RoutingTableCreate, db: AsyncSession = Depends(get_db)):
    table = RoutingTable(
        name=payload.name,
        activates_at=payload.activates_at or datetime.now(timezone.utc),
        deactivates_at=payload.deactivates_at,
    )
    db.add(table)
    await db.commit()
    await db.refresh(table)
    return table


@router.get("", response_model=list[RoutingTableResponse])
async def list_routing_tables(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(RoutingTable).order_by(RoutingTable.created_at.desc()))
    return result.scalars().all()


@router.get("/pattern-suggestions", response_model=list[PatternSuggestion])
async def pattern_suggestions(
    prefix: str,
    pattern: Literal["lowest_cost", "fastest", "slowest"],
    limit: int = Query(default=4, ge=1, le=10),
    db: AsyncSession = Depends(get_db),
):
    """Sugere operadoras para preencher automaticamente as posicoes de uma regra. `lowest_cost`
    usa o custo real das tarifas cadastradas; `fastest`/`slowest` usam a duracao media real das
    chamadas ja processadas para o prefixo (proxy de velocidade -- so retorna operadoras com
    historico real, sem dado fabricado)."""
    if pattern == "lowest_cost":
        return await suggest_lowest_cost(db, prefix, limit)
    return await suggest_by_duration(db, prefix, ascending=(pattern == "fastest"), limit=limit)


@router.get("/{table_id}", response_model=RoutingTableDetail)
async def get_routing_table(table_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(RoutingTable).where(RoutingTable.id == table_id).options(selectinload(RoutingTable.rules).options(_RULE_LOAD_OPTIONS))
    )
    table = result.scalar_one_or_none()
    if table is None:
        raise HTTPException(status_code=404, detail="Routing table not found")
    return table


@router.post("/{table_id}/rules", response_model=RoutingRuleResponse, status_code=201)
async def add_rule(table_id: uuid.UUID, payload: RoutingRuleCreate, db: AsyncSession = Depends(get_db)):
    table = await db.get(RoutingTable, table_id)
    if table is None:
        raise HTTPException(status_code=404, detail="Routing table not found")

    rule = RoutingRule(routing_table_id=table_id, prefix=payload.prefix, account_id=payload.account_id)
    db.add(rule)
    await db.flush()

    for pos_payload in payload.positions:
        position = RoutingRulePosition(
            routing_rule_id=rule.id,
            position=pos_payload.position,
            action=pos_payload.action,
            redirect_table_id=pos_payload.redirect_table_id,
        )
        db.add(position)
        await db.flush()
        for carrier_payload in pos_payload.carriers:
            db.add(
                RoutingPositionCarrier(
                    position_id=position.id,
                    carrier_id=carrier_payload.carrier_id,
                    weight_percent=carrier_payload.weight_percent,
                )
            )

    await db.commit()
    result = await db.execute(select(RoutingRule).where(RoutingRule.id == rule.id).options(_RULE_LOAD_OPTIONS))
    return result.scalar_one()


@router.delete("/{table_id}/rules/{rule_id}", status_code=204)
async def delete_rule(table_id: uuid.UUID, rule_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    rule = await db.get(RoutingRule, rule_id)
    if rule is None or rule.routing_table_id != table_id:
        raise HTTPException(status_code=404, detail="Rule not found")
    await db.delete(rule)
    await db.commit()


@router.post("/{table_id}/activate", response_model=RoutingTableResponse)
async def activate_routing_table(table_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    table = await db.get(RoutingTable, table_id)
    if table is None:
        raise HTTPException(status_code=404, detail="Routing table not found")
    table.status = "active"
    table.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(table)
    return table


@router.post("/{table_id}/clone", response_model=RoutingTableResponse, status_code=201)
async def clone_routing_table(table_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    original = await db.execute(
        select(RoutingTable).where(RoutingTable.id == table_id).options(selectinload(RoutingTable.rules).options(_RULE_LOAD_OPTIONS))
    )
    original_table = original.scalar_one_or_none()
    if original_table is None:
        raise HTTPException(status_code=404, detail="Routing table not found")

    clone = RoutingTable(
        name=f"{original_table.name} (v{original_table.version + 1})",
        status="draft",
        version=original_table.version + 1,
        cloned_from_id=original_table.id,
        activates_at=datetime.now(timezone.utc),
    )
    db.add(clone)
    await db.flush()

    for rule in original_table.rules:
        new_rule = RoutingRule(routing_table_id=clone.id, prefix=rule.prefix, account_id=rule.account_id)
        db.add(new_rule)
        await db.flush()
        for position in rule.positions:
            new_position = RoutingRulePosition(
                routing_rule_id=new_rule.id,
                position=position.position,
                action=position.action,
                redirect_table_id=position.redirect_table_id,
            )
            db.add(new_position)
            await db.flush()
            for pc in position.carriers:
                db.add(
                    RoutingPositionCarrier(
                        position_id=new_position.id,
                        carrier_id=pc.carrier_id,
                        weight_percent=pc.weight_percent,
                    )
                )

    await db.commit()
    await db.refresh(clone)
    return clone
