"""领域模型：User（及其子类 Member / Admin）、Category、Item、Claim、Clue。

作者：李其蔓 2024214355（班级号 13002403）
"""
from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

ITEM_TYPES = ("lost", "found")  # lost=寻物启事（我丢了东西），found=招领启事（我捡到了东西）
ITEM_STATUS = ("published", "claiming", "completed", "closed")
CLAIM_STATUS = ("pending", "approved", "rejected", "completed")
ROLE_MEMBER = "member"
ROLE_ADMIN = "admin"


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    """用户基类；按 role 列做单表继承，Member 与 Admin 是两个子类。"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    nickname: Mapped[str] = mapped_column(String(32), nullable=False)
    phone: Mapped[str] = mapped_column(String(24), default="", nullable=False)
    role: Mapped[str] = mapped_column(String(12), default=ROLE_MEMBER, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    items: Mapped[list["Item"]] = relationship(back_populates="owner", foreign_keys="Item.owner_id")
    claims: Mapped[list["Claim"]] = relationship(back_populates="applicant", foreign_keys="Claim.applicant_id")
    clues: Mapped[list["Clue"]] = relationship(back_populates="author", foreign_keys="Clue.author_id")

    __mapper_args__ = {"polymorphic_on": role, "polymorphic_identity": "user"}

    @property
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN


class Member(User):
    """普通用户（学生 / 教职工）：可以发布启事、提交认领申请、留言提供线索。"""

    __mapper_args__ = {"polymorphic_identity": ROLE_MEMBER}


class Admin(User):
    """管理员：可以维护分类、管理全部启事与认领申请、查看统计概览。"""

    __mapper_args__ = {"polymorphic_identity": ROLE_ADMIN}


class Category(Base):
    """失物分类：证件卡类、电子设备、书籍资料、钥匙、雨伞水杯、其他。"""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    items: Mapped[list["Item"]] = relationship(back_populates="category")


class Item(Base):
    """失物 / 招领启事，状态机：published → claiming → completed，publishing 期间可 closed 下架。"""

    __tablename__ = "items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    type: Mapped[str] = mapped_column(String(8), nullable=False)  # lost / found
    title: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    location: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    happened_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(12), default="published", nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    category: Mapped["Category"] = relationship(back_populates="items")
    owner: Mapped["User"] = relationship(back_populates="items", foreign_keys=[owner_id])
    claims: Mapped[list["Claim"]] = relationship(back_populates="item", cascade="all, delete-orphan")
    clues: Mapped[list["Clue"]] = relationship(back_populates="item", cascade="all, delete-orphan")


class Claim(Base):
    """认领 / 归还申请：申请人对某条启事提交，由启事发布者（或管理员）审批。"""

    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"), nullable=False, index=True)
    applicant_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    note: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(12), default="pending", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    item: Mapped["Item"] = relationship(back_populates="claims")
    applicant: Mapped["User"] = relationship(back_populates="claims", foreign_keys=[applicant_id])


class Clue(Base):
    """线索留言：任何登录用户可在启事下补充线索（多对多联系：User — Item 通过 Clue）。"""

    __tablename__ = "clues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"), nullable=False, index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    content: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    item: Mapped["Item"] = relationship(back_populates="clues")
    author: Mapped["User"] = relationship(back_populates="clues", foreign_keys=[author_id])
