"""화면에 보낼 관광지 데이터.

Supabase에 데이터가 있으면 DB를 읽는다. 아직 설정 전이면
관광공사 API(파일 캐시) 또는 가상 데이터를 대신 보여 준다.
"""

import json
import threading
import time

from fastapi import HTTPException

from . import config
from .db import optional_db
from .tour import call_tour, fetch_groups

CACHE_FILE = config.BACKEND / "cache" / "places.json"
MOCK_FILE = config.BACKEND / "data" / "mockTours.json"
TTL = 24 * 60 * 60
# 가상 데이터의 옛 지역코드를 법정동 코드로 바꾼다.
MOCK_REGIONS = {"1": "11", "6": "26", "32": "51", "39": "50"}
COLUMNS = "contentid,contenttypeid,region_code,title,addr1,tel,mapx,mapy,firstimage,overview"

# 동시에 들어온 요청이 같은 API 호출을 반복하지 않게 막는다.
lock = threading.Lock()


def read_cache() -> dict:
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"fetched_at": 0, "items": [], "overviews": {}}


def write_cache(cache: dict) -> None:
    CACHE_FILE.parent.mkdir(exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")


def mock_items() -> list:
    items = json.loads(MOCK_FILE.read_text(encoding="utf-8"))["items"]
    return [{**p, "lDongRegnCd": MOCK_REGIONS.get(p["areacode"], "")} for p in items]


def from_row(row: dict) -> dict:
    return {**row, "lDongRegnCd": row["region_code"]}


def from_api(key: str) -> list:
    with lock:
        cache = read_cache()
        if cache["items"] and time.time() - cache["fetched_at"] < TTL:
            return cache["items"]
        try:
            items = fetch_groups(key)
        except HTTPException:
            if cache["items"]:
                return cache["items"]
            raise
        cache.update(fetched_at=time.time(), items=items)
        write_cache(cache)
        return items


def all_places() -> dict:
    db = optional_db()
    if db is not None:
        rows = db.select("places", {"select": COLUMNS, "order": "title.asc", "limit": 1000})
        if rows:
            return {"source": "supabase", "items": [from_row(r) for r in rows]}
    key = config.tour_api_key()
    if key:
        return {"source": "tourapi", "items": from_api(key)}
    return {"source": "mock", "items": mock_items()}


def fetch_overview(contentid: str, key: str) -> str:
    found, _ = call_tour(key, "detailCommon2", contentId=contentid)
    return found[0].get("overview", "") if found else ""


def overview(contentid: str) -> str:
    """설명은 목록 응답에 없어서, 상세를 볼 때 한 곳씩 받아 저장한다."""
    key = config.tour_api_key()
    db = optional_db()
    if db is not None:
        rows = db.select("places", {"select": "overview", "contentid": f"eq.{contentid}"})
        if rows:
            if rows[0]["overview"] or not key:
                return rows[0]["overview"]
            text = fetch_overview(contentid, key)
            db.update("places", {"contentid": f"eq.{contentid}"}, {"overview": text})
            return text
    if not key:
        return next((p["overview"] for p in mock_items() if p["contentid"] == contentid), "")
    with lock:
        cache = read_cache()
        if contentid in cache["overviews"]:
            return cache["overviews"][contentid]
        # 목록에 있는 곳만 조회해 호출 한도를 지킨다.
        if not any(p["contentid"] == contentid for p in cache["items"]):
            raise HTTPException(404, "없는 관광지입니다")
        text = fetch_overview(contentid, key)
        cache["overviews"][contentid] = text
        write_cache(cache)
        return text
