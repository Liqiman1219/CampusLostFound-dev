"""统计概览接口：/api/stats/overview。

作者：李其蔓 2024214355
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..deps import get_db
from ..services import stats_service

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    return stats_service.overview(db)
