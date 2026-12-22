"""화면용 관광지 데이터. 하루 호출 한도(1,000건)를 아끼려고 파일에 캐시한다."""

import json
import threading
import time
from pathlib import Path

from fastapi import HTTPException

BACKEND = Path(__file__).resolve().parents[1]
CACHE_FILE = BACKEND / "cache" / "places.json"
MOCK_FILE = BACKEND.parent / "src" / "data" / "mockTours.json"
TTL = 24 * 60 * 60
PER_GROUP = 30
# 법정동 시·도 코드 (ldongCode2로 확인): 서울, 부산, 강원, 제주
REGIONS = ["11", "26", "51", "50"]
TYPE_IDS = ["12", "14", "15", "39"]
# 가상 데이터의 옛 지역코드를 법정동 코드로 바꾼다.
MOCK_REGIONS = {"1": "11", "6": "26", "32": "51", "39": "50"}

# 동시에 들어온 요청이 같은 호출을 반복하지 않게 막는다.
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


def all_places(key: str, call_tour) -> dict:
    if not key:
        return {"source": "mock", "items": mock_items()}
    with lock:
        cache = read_cache()
        if cache["items"] and time.time() - cache["fetched_at"] < TTL:
            return {"source": "tourapi", "items": cache["items"]}
        try:
            items = []
            for region in REGIONS:
                for type_id in TYPE_IDS:
                    # arrange=Q: 대표 이미지가 있는 것만, 최근 수정순
                    found, _ = call_tour(
                        key,
                        "areaBasedList2",
                        lDongRegnCd=region,
                        contentTypeId=type_id,
                        arrange="Q",
                        numOfRows=PER_GROUP,
                        pageNo=1,
                    )
                    items += found
        except HTTPException:
            # 새로 받지 못하면 지난 데이터를 그대로 쓴다.
            if cache["items"]:
                return {"source": "tourapi", "items": cache["items"]}
            raise
        cache.update(fetched_at=time.time(), items=items)
        write_cache(cache)
        return {"source": "tourapi", "items": items}


def overview(contentid: str, key: str, call_tour) -> str:
    """설명은 목록 응답에 없어서, 상세를 볼 때 한 곳씩 받아 둔다."""
    if not key:
        return next((p["overview"] for p in mock_items() if p["contentid"] == contentid), "")
    with lock:
        cache = read_cache()
        if contentid in cache["overviews"]:
            return cache["overviews"][contentid]
        # 목록에 있는 곳만 조회해 호출 한도를 지킨다.
        if not any(p["contentid"] == contentid for p in cache["items"]):
            raise HTTPException(404, "없는 관광지입니다")
        found, _ = call_tour(key, "detailCommon2", contentId=contentid)
        text = found[0].get("overview", "") if found else ""
        cache["overviews"][contentid] = text
        write_cache(cache)
        return text
