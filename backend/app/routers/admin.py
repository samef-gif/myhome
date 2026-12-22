from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException

from .. import images, security
from ..db import get_db
from ..schemas import AdminStatus

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(security.require_admin)])


@router.get("/reports")
def list_reports(db=Depends(get_db)):
    return {"items": db.select("reports", {
        "select": "id,post_id,comment_id,reason,created_at,posts(title,status),comments(body,status)",
        "order": "created_at.desc",
        "limit": 200,
    })}


@router.patch("/{kind}/{item_id}")
def set_status(kind: Literal["posts", "comments"], item_id: int, data: AdminStatus, db=Depends(get_db)):
    values: dict = {"status": data.status}
    if data.status == "visible":
        # 복구한 글은 신고로 다시 자동 숨김되지 않는다.
        values["reviewed_at"] = datetime.now(timezone.utc).isoformat()
    if not db.update(kind, {"id": f"eq.{item_id}"}, values):
        raise HTTPException(404, "대상이 없습니다.")
    if kind == "posts" and data.status == "deleted":
        images.remove_all(db, item_id)
    return {"ok": True}
