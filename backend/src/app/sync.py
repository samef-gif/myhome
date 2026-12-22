"""관광 데이터를 받아 Supabase의 places 테이블에 넣는다.

실행: backend/src 폴더에서  python -m app.sync
"""

import sys
from datetime import datetime, timezone

from . import config
from .db import optional_db
from .tour import fetch_groups


def to_row(item: dict, synced_at: str) -> dict:
    return {
        "contentid": item["contentid"],
        "contenttypeid": item["contenttypeid"],
        "region_code": item.get("lDongRegnCd", ""),
        "title": item.get("title", ""),
        "addr1": item.get("addr1", ""),
        "tel": item.get("tel", ""),
        "mapx": item.get("mapx", ""),
        "mapy": item.get("mapy", ""),
        "firstimage": item.get("firstimage", ""),
        "cpyrht_div_cd": item.get("cpyrhtDivCd", ""),
        "modifiedtime": item.get("modifiedtime", ""),
        "synced_at": synced_at,
    }


def sync(db, key: str) -> int:
    # 모두 받은 뒤에 저장한다. 중간에 실패하면 DB의 기존 데이터는 그대로다.
    items = fetch_groups(key)
    now = datetime.now(timezone.utc).isoformat()
    rows = {item["contentid"]: to_row(item, now) for item in items}
    old = {
        r["contentid"]: r["modifiedtime"]
        for r in db.select("places", {"select": "contentid,modifiedtime"})
    }
    if rows:
        db.insert("places", list(rows.values()), upsert_on="contentid")
    # 내용이 바뀐 곳은 설명을 비워 다음에 다시 받게 한다.
    for contentid, row in rows.items():
        if contentid in old and old[contentid] != row["modifiedtime"]:
            db.update("places", {"contentid": f"eq.{contentid}"}, {"overview": ""})
    return len(rows)


def main() -> None:
    db, key = optional_db(), config.tour_api_key()
    if db is None or not key:
        sys.exit("backend/.env에 SUPABASE_URL, SUPABASE_SECRET_KEY, TOUR_API_KEY가 모두 필요합니다.")
    print(f"{sync(db, key)} places saved")


if __name__ == "__main__":
    main()
