"""백엔드가 읽어 온 관광지를 표로 보여 주는 개발용 화면."""

from html import escape

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from .. import places
from ..tour import TYPES

router = APIRouter()
COLUMNS = [("contentid", "콘텐츠 ID"), ("title", "이름"), ("contenttypeid", "분류"), ("addr1", "주소"),
           ("tel", "전화"), ("mapx", "경도"), ("mapy", "위도"), ("firstimage", "이미지")]
SOURCES = {"supabase": "Supabase DB", "tourapi": "관광공사 API (파일 캐시)", "mock": "가상 데이터"}


def cell(name: str, value: str) -> str:
    if name == "contenttypeid":
        value = TYPES.get(value, value)
    if name == "firstimage" and value.startswith(("http://", "https://")):
        return f'<img src="{escape(value)}" alt="" width="90">'
    return escape(value) or '<span class="none">없음</span>'


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def table():
    data = places.all_places()
    rows = data["items"]
    head = "".join(f"<th>{label}</th>" for _, label in COLUMNS)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell(n, str(p.get(n) or ''))}</td>" for n, _ in COLUMNS) + "</tr>"
        for p in rows[:50]
    )
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><title>백엔드 데이터</title>
<style>
body {{ font: 14px/1.5 'Malgun Gothic', sans-serif; margin: 24px; color: #1d2b25; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #dde4de; padding: 6px 10px; text-align: left; }}
th {{ background: #1f5c43; color: #fff; }}
.none {{ color: #98a39d; }}
</style></head><body>
<h1>백엔드가 가져온 데이터</h1>
<p>출처: <b>{SOURCES[data["source"]]}</b> · 전체 {len(rows)}곳 중 {min(len(rows), 50)}곳 · <a href="/docs">API 문서</a></p>
<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>
</body></html>"""
