"""요청 형식과 길이 제한."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, StringConstraints

Nickname = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Body = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
CommentBody = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
NewPassword = Annotated[str, StringConstraints(min_length=4, max_length=72)]
Password = Annotated[str, StringConstraints(min_length=1, max_length=72)]


class PostEdit(BaseModel):
    password: Password
    nickname: Nickname = ""
    title: Title
    body: Body


class PasswordIn(BaseModel):
    password: Password


class LikeIn(BaseModel):
    visitor_id: UUID


class CommentIn(BaseModel):
    nickname: Nickname = ""
    body: CommentBody
    password: NewPassword


class ReportIn(BaseModel):
    target_type: Literal["post", "comment"]
    target_id: int
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""


class AdminStatus(BaseModel):
    status: Literal["visible", "hidden", "deleted"]
