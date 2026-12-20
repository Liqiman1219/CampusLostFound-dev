"""FastAPI 依赖：数据库会话、登录用户、管理员校验。

作者：李其蔓 2024214355
"""
from typing import Optional

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from .models import User
from .security import read_token


def get_db(request: Request):
    session: Session = request.app.state.SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _resolve_user(request: Request, db: Session, authorization: Optional[str]) -> Optional[User]:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    info = read_token(authorization.split(" ", 1)[1].strip(), request.app.state.settings.secret_key)
    if not info:
        return None
    user = db.get(User, info[0])
    return user


def current_user(request: Request, authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)) -> User:
    user = _resolve_user(request, db, authorization)
    if user is None:
        raise HTTPException(status_code=401, detail="未登录或登录已过期，请重新登录")
    return user


def optional_user(request: Request, authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)) -> Optional[User]:
    return _resolve_user(request, db, authorization)


def admin_required(user: User = Depends(current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="该操作需要管理员权限")
    return user
