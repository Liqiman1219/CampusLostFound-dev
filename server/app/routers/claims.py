"""认领申请接口：/api/claims/*。

作者：李其蔓 2024214355
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..deps import current_user, get_db
from ..models import User
from ..serializers import claim_public
from ..services import claim_service

router = APIRouter(prefix="/claims", tags=["claims"])


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc) or "记录不存在")
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc) or "没有权限")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/my")
def my_claims(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"claims": [claim_public(c) for c in claim_service.list_my_claims(db, user)]}


@router.post("/{claim_id}/approve")
def approve(claim_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return claim_public(_call(claim_service.approve_claim, db, user, claim_id))


@router.post("/{claim_id}/reject")
def reject(claim_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return claim_public(_call(claim_service.reject_claim, db, user, claim_id))


@router.post("/{claim_id}/complete")
def complete(claim_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return claim_public(_call(claim_service.complete_claim, db, user, claim_id))
