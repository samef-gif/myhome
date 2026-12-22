"""FastAPI 시작점. 실행: uvicorn app.main:app --app-dir backend/src --port 8000"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .db import optional_db
from .routers import admin, places, posts, preview, reports

app = FastAPI(title="주말 여행지 API")
for module in (places, posts, reports, admin, preview):
    app.include_router(module.router)

FIELD_NAMES = {"title": "제목", "body": "본문", "password": "비밀번호", "nickname": "닉네임"}


@app.exception_handler(RequestValidationError)
def invalid_input(request: Request, exc: RequestValidationError):
    # 입력값(비밀번호 등)은 응답에 되돌려 보내지 않는다.
    names = {FIELD_NAMES.get(str(e["loc"][-1]), str(e["loc"][-1])) for e in exc.errors()}
    return JSONResponse({"detail": f"입력을 확인해 주세요: {', '.join(sorted(names))}"}, status_code=400)


@app.get("/api/status")
def status():
    """Supabase가 연결됐고 테이블이 있는지 알려 준다."""
    db = optional_db()
    if db is None:
        return {"database": "not_configured"}
    try:
        db.select("posts", {"select": "id", "limit": 1})
    except Exception:
        return {"database": "error"}
    return {"database": "ok"}
