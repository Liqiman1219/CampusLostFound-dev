"""启事接口：/api/items/*，含检索、发布、修改、下架/上架、删除、线索留言与认领提交。

作者：李其蔓 2024214355（班级号 13002403）
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import admin_required, current_user, get_db, optional_user
from ..models import Category, User
from ..schemas import CategoryIn, ClaimIn, ClueIn, ItemIn
from ..serializers import category_public, claim_public, clue_public
from ..services import claim_service, item_service

router = APIRouter(tags=["items"])


def _call(fn, *args, **kwargs):
    """把服务层的三类业务异常翻译成对应的 HTTP 状态码。"""
    try:
        return fn(*args, **kwargs)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc) or "记录不存在")
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc) or "没有权限")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    rows = db.scalars(select(Category).order_by(Category.sort_order, Category.id)).all()
    return {"categories": [category_public(c) for c in rows]}


@router.post("/categories", status_code=201)
def create_category(data: CategoryIn, _admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    if db.scalars(select(Category).where(Category.name == data.name)).first():
        raise HTTPException(status_code=400, detail="该分类已存在")
    cat = Category(name=data.name.strip())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return category_public(cat)


@router.get("/items")
def list_items(
    q: Optional[str] = None,
    type: Optional[str] = Query(default=None, description="lost / found"),
    category_id: Optional[int] = None,
    status: Optional[str] = None,
    mine: int = 0,
    page: int = 1,
    page_size: int = 9,
    db: Session = Depends(get_db),
    viewer: Optional[User] = Depends(optional_user),
):
    owner_id = None
    include_closed = False
    if mine == 1:
        if viewer is None:
            raise HTTPException(status_code=401, detail="请先登录查看我的发布")
        owner_id = viewer.id
        include_closed = True
    items, total = item_service.list_items(
        db,
        q=q,
        item_type=type,
        category_id=category_id,
        status=status,
        owner_id=owner_id,
        include_closed=include_closed,
        page=page,
        page_size=page_size,
    )
    pages = (total + max(1, min(page_size, 50)) - 1) // max(1, min(page_size, 50))
    return {
        "items": [item_service.serialize_card(it) for it in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }


@router.get("/items/{item_id}")
def get_item(item_id: int, db: Session = Depends(get_db)):
    item = item_service._load_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="启事不存在")
    return item_service.serialize_detail(item)


@router.post("/items", status_code=201)
def create_item(
    data: ItemIn,
    request: Request,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    item = _call(item_service.create_item, db, user, data, request.app.state.settings)
    return item_service.serialize_detail(item)


@router.put("/items/{item_id}")
def update_item(item_id: int, data: ItemIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = _call(item_service.update_item, db, user, item_id, data)
    return item_service.serialize_detail(item)


@router.post("/items/{item_id}/close")
def close_item(item_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = _call(item_service.close_item, db, user, item_id)
    return item_service.serialize_detail(item)


@router.post("/items/{item_id}/reopen")
def reopen_item(item_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = _call(item_service.reopen_item, db, user, item_id)
    return item_service.serialize_detail(item)


@router.delete("/items/{item_id}")
def delete_item(item_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _call(item_service.delete_item, db, user, item_id)
    return {"ok": True}


@router.get("/items/{item_id}/claims")
def list_item_claims(item_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = item_service._load_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="启事不存在")
    claims = _call(claim_service.list_claims_of_item, db, item, user)
    return {"claims": [claim_public(c) for c in claims]}


@router.post("/items/{item_id}/claims", status_code=201)
def apply_claim(item_id: int, data: ClaimIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = item_service._load_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="启事不存在")
    claim = _call(claim_service.apply_claim, db, item, user, data)
    return claim_public(claim)


@router.get("/items/{item_id}/clues")
def list_clues(item_id: int, db: Session = Depends(get_db)):
    item = item_service._load_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="启事不存在")
    return {"clues": [clue_public(c) for c in item_service.list_clues(db, item_id)]}


@router.post("/items/{item_id}/clues", status_code=201)
def add_clue(item_id: int, data: ClueIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    clue = _call(item_service.add_clue, db, item_id, user, data)
    return clue_public(clue)
