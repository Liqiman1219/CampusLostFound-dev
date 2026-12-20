"""模型 → 字典 的序列化函数。

作者：李其蔓 2024214355
"""
from .models import Category, Claim, Clue, Item, User


def iso(dt):
    return dt.isoformat() + "Z" if dt else None


def user_public(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "nickname": user.nickname,
        "phone": user.phone,
        "role": user.role,
        "is_admin": user.is_admin,
        "created_at": iso(user.created_at),
    }


def category_public(cat: Category) -> dict:
    return {"id": cat.id, "name": cat.name, "sort_order": cat.sort_order}


def _owner_brief(user: User) -> dict:
    return {"id": user.id, "nickname": user.nickname}


def item_card(item: Item) -> dict:
    claims = item.claims or []
    clues = item.clues or []
    return {
        "id": item.id,
        "type": item.type,
        "title": item.title,
        "status": item.status,
        "location": item.location,
        "happened_at": item.happened_at.isoformat() if item.happened_at else None,
        "category": category_public(item.category),
        "owner": _owner_brief(item.owner),
        "claims_count": len([c for c in claims if c.status in ("pending", "approved")]),
        "clues_count": len(clues),
        "created_at": iso(item.created_at),
    }


def item_detail(item: Item) -> dict:
    data = item_card(item)
    data.update(
        {
            "description": item.description,
            "updated_at": iso(item.updated_at),
            "owner": {
                "id": item.owner.id,
                "nickname": item.owner.nickname,
                "phone": item.owner.phone,
            },
        }
    )
    return data


def claim_public(claim: Claim) -> dict:
    return {
        "id": claim.id,
        "item_id": claim.item_id,
        "item_title": claim.item.title if claim.item else None,
        "item_type": claim.item.type if claim.item else None,
        "applicant": _owner_brief(claim.applicant),
        "note": claim.note,
        "status": claim.status,
        "created_at": iso(claim.created_at),
        "decided_at": iso(claim.decided_at),
    }


def clue_public(clue: Clue) -> dict:
    return {
        "id": clue.id,
        "item_id": clue.item_id,
        "content": clue.content,
        "author": _owner_brief(clue.author),
        "created_at": iso(clue.created_at),
    }
