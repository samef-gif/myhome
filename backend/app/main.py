"""관광지 데이터를 가져와 JSON과 표로 보여 주는 백엔드.

backend/.env에 TOUR_API_KEY가 있으면 관광공사 API를 실제로 호출하고,
없으면 화면이 쓰는 가상 데이터(src/data/mockTours.json)를 돌려준다.
"""

import json
from html import escape
from pathlib import Path
from urllib.parse import unquote

import httpx
from dotenv import dotenv_values
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse

from . import places

BACKEND = Path(__file__).resolve().parents[1]
MOCK_FILE = BACKEND.parent / "src" / "data" / "mockTours.json"
TOUR_URL = "https://apis.data.go.kr/B551011/KorService2"
TYPES = {"12": "관광지", "14": "문화시설", "15": "축제공연행사", "39": "음식점"}
COLUMNS = [
    ("contentid", "콘텐츠 ID"),
    ("title", "이름"),
    ("contenttypeid", "분류"),
    ("addr1", "주소"),
    ("tel", "전화"),
    ("mapx", "경도"),
    ("mapy", "위도"),
    ("firstimage", "이미지"),
]

app = FastAPI(title="주말 여행지 API")


def api_key() -> str:
    # 요청마다 읽으므로 키를 넣은 뒤 서버를 다시 켜지 않아도 된다.
    key = dotenv_values(BACKEND / ".env").get("TOUR_API_KEY") or ""
    key = key.strip()
    return unquote(key) if "%" in key else key


def call_tour(key: str, operation: str, **extra) -> tuple[list, int]:
    params = {"serviceKey": key, "MobileOS": "WEB", "MobileApp": "myhome", "_type": "json", **extra}
    # 예외 메시지에는 인증키가 든 주소가 들어 있으므로 그대로 내보내지 않는다.
    try:
        res = httpx.get(f"{TOUR_URL}/{operation}", params=params, timeout=15)
    except httpx.HTTPError as e:
        raise HTTPException(502, f"관광공사 API에 연결하지 못했습니다 ({type(e).__name__})") from None
    try:
        data = res.json()
        response = data["response"]
        if response["header"]["resultCode"] != "0000":
            raise HTTPException(502, f"관광공사 API 오류: {response['header']['resultMsg']}")
        body = response["body"]
        # 0건이면 items가 빈 문자열, 1건이면 item이 객체로 올 수 있다.
        item = body["items"]["item"] if body["items"] else []
        return (item if isinstance(item, list) else [item]), int(body["totalCount"])
    except (ValueError, KeyError, TypeError):
        try:
            reason = data["OpenAPI_ServiceResponse"]["cmmMsgHeader"]["returnAuthMsg"]
        except (NameError, KeyError, TypeError):
            reason = "알 수 없는 응답"
        raise HTTPException(502, f"관광공사 API 오류: {reason} (HTTP {res.status_code})") from None


def load(content_type: str, rows: int, page: int) -> dict:
    key = api_key()
    if key:
        extra = {"numOfRows": rows, "pageNo": page}
        if content_type:
            extra["contentTypeId"] = content_type
        items, total = call_tour(key, "areaBasedList2", **extra)
        return {"source": "tourapi", "total": total, "items": items}
    items = json.loads(MOCK_FILE.read_text(encoding="utf-8"))["items"]
    if content_type:
        items = [p for p in items if p["contenttypeid"] == content_type]
    start = (page - 1) * rows
    return {"source": "mock", "total": len(items), "items": items[start : start + rows]}


@app.get("/api/places")
def get_places():
    return places.all_places(api_key(), call_tour)


@app.get("/api/places/{contentid}")
def get_place(contentid: str):
    return {"contentid": contentid, "overview": places.overview(contentid, api_key(), call_tour)}


def cell(name: str, value: str) -> str:
    if name == "contenttypeid":
        value = TYPES.get(value, value)
    if name == "firstimage" and value.startswith(("http://", "https://")):
        return f'<img src="{escape(value)}" alt="" width="90">'
    return escape(value) or '<span class="none">없음</span>'


@app.get("/", response_class=HTMLResponse)
def table(
    contentTypeId: str = Query("", pattern="^(12|14|15|39)?$"),
    rows: int = Query(20, ge=1, le=100),
    page: int = Query(1, ge=1),
):
    error = ""
    try:
        data = load(contentTypeId, rows, page)
    except HTTPException as e:
        data, error = {"source": "tourapi", "total": 0, "items": []}, str(e.detail)
    source = "관광공사 API 실제 데이터" if data["source"] == "tourapi" else "가상 데이터 (backend/.env에 인증키가 없음)"
    links = " ".join(
        f'<a href="/?contentTypeId={code}">{name}</a>' for code, name in [("", "전체"), *TYPES.items()]
    )
    head = "".join(f"<th>{label}</th>" for _, label in COLUMNS)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell(n, str(p.get(n) or ''))}</td>" for n, _ in COLUMNS) + "</tr>"
        for p in data["items"]
    )
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><title>백엔드 데이터</title>
<style>
body {{ font: 14px/1.5 'Malgun Gothic', sans-serif; margin: 24px; color: #1d2b25; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #dde4de; padding: 6px 10px; text-align: left; }}
th {{ background: #1f5c43; color: #fff; }}
a {{ margin-right: 10px; }}
.none {{ color: #98a39d; }}
.err {{ color: #c0392b; font-weight: 700; }}
</style></head><body>
<h1>백엔드가 가져온 데이터</h1>
<p>출처: <b>{source}</b> · 전체 {data["total"]}건 중 {len(data["items"])}건 · <a href="/docs">API 문서</a></p>
<p>{links}</p>
<p class="err">{escape(error)}</p>
<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>
</body></html>"""
