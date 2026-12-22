"""한국관광공사 TourAPI(KorService2) 호출."""

import httpx
from fastapi import HTTPException

from . import outbound

TOUR_URL = "https://apis.data.go.kr/B551011/KorService2"
# 법정동 시·도 코드 (ldongCode2로 확인): 서울, 부산, 강원, 제주
REGIONS = ["11", "26", "51", "50"]
TYPES = {"12": "관광지", "14": "문화시설", "15": "축제공연행사", "39": "음식점"}
PER_GROUP = 30


def call_tour(key: str, operation: str, **extra) -> tuple[list, int]:
    params = {"serviceKey": key, "MobileOS": "WEB", "MobileApp": "myhome", "_type": "json", **extra}
    # 예외 메시지에는 인증키가 든 주소가 들어 있으므로 그대로 내보내지 않는다.
    try:
        with outbound.client() as http:
            res = http.get(f"{TOUR_URL}/{operation}", params=params)
    except httpx.HTTPError as e:
        raise HTTPException(502, f"관광공사 API에 연결하지 못했습니다 ({type(e).__name__})") from None
    data = None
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
        except (KeyError, TypeError):
            reason = "알 수 없는 응답"
        raise HTTPException(502, f"관광공사 API 오류: {reason} (HTTP {res.status_code})") from None


def fetch_groups(key: str) -> list:
    """지역 × 분류마다 대표 이미지가 있는 곳을 최근 수정순으로 받는다 (16건 호출)."""
    items = []
    for region in REGIONS:
        for type_id in TYPES:
            found, _ = call_tour(
                key, "areaBasedList2", lDongRegnCd=region, contentTypeId=type_id,
                arrange="Q", numOfRows=PER_GROUP, pageNo=1,
            )
            items += found
    return items
