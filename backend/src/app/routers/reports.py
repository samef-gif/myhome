from fastapi import APIRouter, Depends, HTTPException, Request

from .. import security
from ..db import Conflict, get_db
from ..schemas import ReportIn

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.post("")
def report(data: ReportIn, request: Request, db=Depends(get_db)):
    table = "posts" if data.target_type == "post" else "comments"
    if not db.select(table, {"select": "id", "id": f"eq.{data.target_id}", "status": "eq.visible"}):
        raise HTTPException(404, "없는 글이에요.")
    ip = security.ip_hash(request)
    security.limiter.check(f"report:{ip}", 10, 60)
    try:
        db.insert("reports", {f"{data.target_type}_id": data.target_id, "ip_hash": ip, "reason": data.reason})
    except Conflict:
        return {"ok": True, "already": True}
    return {"ok": True, "already": False}
