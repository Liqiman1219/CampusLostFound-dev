"""统计概览（管理端首页用）。

作者：李其蔓 2024214355
"""
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .. import serializers
from ..models import Category, Claim, Clue, Item


def overview(db: Session) -> dict:
    items = list(
        db.scalars(
            select(Item).options(
                selectinload(Item.category), selectinload(Item.owner), selectinload(Item.claims), selectinload(Item.clues)
            )
        ).unique()
    )
    claims = list(db.scalars(select(Claim)).all())
    clues_total = len(db.scalars(select(Clue)).all() or [])
    categories = list(db.scalars(select(Category).order_by(Category.sort_order, Category.id)).all())

    by_status = {"published": 0, "claiming": 0, "completed": 0, "closed": 0}
    by_type = {"lost": 0, "found": 0}
    by_category = {c.name: 0 for c in categories}
    for it in items:
        if it.status in by_status:
            by_status[it.status] += 1
        if it.type in by_type:
            by_type[it.type] += 1
        if it.category and it.category.name in by_category:
            by_category[it.category.name] += 1

    total = len(items)
    completed = by_status["completed"]
    latest = sorted(items, key=lambda x: x.created_at, reverse=True)[:5]
    return {
        "items_total": total,
        "by_status": by_status,
        "by_type": by_type,
        "by_category": [{"name": k, "count": v} for k, v in by_category.items()],
        "claims_total": len(claims),
        "claims_pending": len([c for c in claims if c.status == "pending"]),
        "clues_total": clues_total,
        "completion_rate": round(completed / total * 100, 1) if total else 0.0,
        "latest_items": [serializers.item_card(x) for x in latest],
    }
