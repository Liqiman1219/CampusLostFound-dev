"""请求体校验模型（Pydantic）。

作者：李其蔓 2024214355
"""
from datetime import date

from pydantic import BaseModel, Field
from typing import Literal, Optional


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=20, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=6, max_length=64)
    nickname: str = Field(min_length=1, max_length=20)
    phone: str = Field(default="", max_length=24)


class LoginIn(BaseModel):
    username: str
    password: str


class ItemIn(BaseModel):
    type: Literal["lost", "found"]
    title: str = Field(min_length=1, max_length=60)
    description: str = Field(default="", max_length=1000)
    category_id: int
    location: str = Field(default="", max_length=60)
    happened_at: Optional[date] = None


class ClaimIn(BaseModel):
    note: str = Field(default="", max_length=200)


class ClueIn(BaseModel):
    content: str = Field(min_length=1, max_length=200)


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=32)
