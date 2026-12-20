"""启事（Item）相关的业务规则：检索、发布、修改、下架/重新上架、删除、线索留言。

作者：李其蔓 2024214355（班级号 13002403）
"""
from sqlalchemy import case, select
from sqlalchemy.orm import Session, selectinload

from .. import serializers
from ..config import Settings
from ..models import Category, Claim, Clue, Item, User, utcnow
from ..schemas import ItemIn, ClueIn

STATUS_ORDER = {"published": 0, "claiming": 1, "completed": 2, "closed": 3}


def _load_item(db: Session, item_id: int) -> Item | None:
    stmt = (
        select(Item)
        .where(Item.id == item_id)
        .options(
            selectinload(Item.category),
            selectinload(Item.owner),
            selectinload(Item.claims),
            selectinload(Item.clues),
        )
    )
    return db.scalars(stmt).first()


def get_category(db: Session, category_id: int) -> Category:
    cat = db.get(Category, category_id)
    if not cat:
        raise ValueError("所选分类不存在")
    return cat


def list_items(
    db: Session,
    *,
    q: str | None = None,
    item_type: str | None = None,
    category_id: int | None = None,
    status: str | None = None,
    owner_id: int | None = None,
    include_closed: bool = False,
    page: int = 1,
    page_size: int = 9,
) -> tuple[list[Item], int]:
    """检索启事。默认不返回已下架（closed）的记录；自己的列表可带 include_closed=True。"""
    stmt = (
        select(Item)
        .options(
            selectinload(Item.category),
            selectinload(Item.owner),
            selectinload(Item.claims),
            selectinload(Item.clues),
        )
        .order_by(
            case(
                (Item.status == "published", 0),
                (Item.status == "claiming", 1),
                (Item.status == "completed", 2),
                else_=3,
            ),
            Item.created_at.desc(),
            Item.id.desc(),
        )
    )
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(Item.title.like(like) | Item.description.like(like) | Item.location.like(like))
    if item_type in ("lost", "found"):
        stmt = stmt.where(Item.type == item_type)
    if category_id:
        stmt = stmt.where(Item.category_id == category_id)
    if status in ("published", "claiming", "completed", "closed"):
        stmt = stmt.where(Item.status == status)
    elif not include_closed:
        stmt = stmt.where(Item.status != "closed")
    if owner_id:
        stmt = stmt.where(Item.owner_id == owner_id)

    all_rows = list(db.scalars(stmt).unique())
    total = len(all_rows)
    page = max(1, page)
    page_size = min(max(1, page_size), 50)
    start = (page - 1) * page_size
    return all_rows[start : start + page_size], total


def create_item(db: Session, owner: User, data: ItemIn, settings: Settings) -> Item:
    owned = db.scalars(select(Item).where(Item.owner_id == owner.id)).all()
    if len(owned) >= settings.max_items_per_user:
        raise ValueError(f"每人最多发布 {settings.max_items_per_user} 条启事，请先清理旧启事")
    get_category(db, data.category_id)
    item = Item(
        type=data.type,
        title=data.title.strip(),
        description=(data.description or "").strip(),
        location=(data.location or "").strip(),
        happened_at=data.happened_at,
        status="published",
        category_id=data.category_id,
        owner_id=owner.id,
    )
    db.add(item)
    db.commit()
    return _load_item(db, item.id)


def can_manage(user: User, item: Item) -> bool:
    return user.is_admin or item.owner_id == user.id


def update_item(db: Session, actor: User, item_id: int, data: ItemIn) -> Item:
    item = _load_item(db, item_id)
    if not item:
        raise LookupError("启事不存在")
    if not can_manage(actor, item):
        raise PermissionError("只有发布者或管理员可以修改这条启事")
    if item.status != "published":
        raise ValueError("只有展示中的启事可以修改")
    new_cat = get_category(db, data.category_id)
    item.type = data.type
    item.title = data.title.strip()
    item.description = (data.description or "").strip()
    item.location = (data.location or "").strip()
    item.happened_at = data.happened_at
    item.category = new_cat
    item.category_id = new_cat.id
    db.commit()
    return _load_item(db, item_id)


def close_item(db: Session, actor: User, item_id: int) -> Item:
    item = _load_item(db, item_id)
    if not item:
        raise LookupError("启事不存在")
    if not can_manage(actor, item):
        raise PermissionError("只有发布者或管理员可以下架这条启事")
    if item.status != "published":
        raise ValueError("只有展示中的启事可以下架")
    item.status = "closed"
    db.commit()
    return _load_item(db, item_id)


def reopen_item(db: Session, actor: User, item_id: int) -> Item:
    item = _load_item(db, item_id)
    if not item:
        raise LookupError("启事不存在")
    if not can_manage(actor, item):
        raise PermissionError("只有发布者或管理员可以重新上架这条启事")
    if item.status != "closed":
        raise ValueError("只有已下架的启事可以重新上架")
    item.status = "published"
    db.commit()
    return _load_item(db, item_id)


def delete_item(db: Session, actor: User, item_id: int) -> None:
    item = _load_item(db, item_id)
    if not item:
        raise LookupError("启事不存在")
    if not can_manage(actor, item):
        raise PermissionError("只有发布者或管理员可以删除这条启事")
    locked = [c for c in item.claims if c.status in ("approved", "completed")]
    if locked:
        raise ValueError("该启事已有确认的认领记录，不能删除")
    db.delete(item)
    db.commit()


def list_clues(db: Session, item_id: int) -> list[Clue]:
    stmt = (
        select(Clue)
        .where(Clue.item_id == item_id)
        .options(selectinload(Clue.author))
        .order_by(Clue.created_at.asc(), Clue.id.asc())
    )
    return list(db.scalars(stmt))


def add_clue(db: Session, item_id: int, author: User, data: ClueIn) -> Clue:
    item = _load_item(db, item_id)
    if not item:
        raise LookupError("启事不存在")
    if item.status in ("completed", "closed"):
        raise ValueError("该启事已结束或已下架，不能再留言")
    clue = Clue(item_id=item_id, author_id=author.id, content=data.content.strip())
    db.add(clue)
    db.commit()
    db.refresh(clue)
    return clue


def serialize_card(item: Item) -> dict:
    return serializers.item_card(item)


def serialize_detail(item: Item) -> dict:
    return serializers.item_detail(item)
