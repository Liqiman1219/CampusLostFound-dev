"""认证接口：/api/auth/*。

作者：李其蔓 2024214355
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import current_user, get_db
from ..models import Member, User
from ..schemas import LoginIn, RegisterIn
from ..security import hash_password, make_token, verify_password
from ..serializers import user_public

router = APIRouter(prefix="/auth", tags=["auth"])


def _issue_token(request: Request, user: User) -> str:
    settings = request.app.state.settings
    return make_token(user.id, user.role, settings.secret_key, settings.token_ttl_hours)


@router.post("/register", status_code=201)
def register(data: RegisterIn, request: Request, db: Session = Depends(get_db)):
    if db.scalars(select(User).where(User.username == data.username)).first():
        raise HTTPException(status_code=400, detail="用户名已被注册，请换一个")
    user = Member(
        username=data.username,
        password_hash=hash_password(data.password),
        nickname=data.nickname.strip(),
        phone=(data.phone or "").strip(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": _issue_token(request, user), "user": user_public(user)}


@router.post("/login")
def login(data: LoginIn, request: Request, db: Session = Depends(get_db)):
    user = db.scalars(select(User).where(User.username == data.username)).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码不正确")
    return {"token": _issue_token(request, user), "user": user_public(user)}


@router.post("/logout")
def logout():
    # 令牌为无状态签名串，退出登录由前端丢弃本地令牌即可
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return user_public(user)
