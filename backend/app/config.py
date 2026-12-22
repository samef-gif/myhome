"""backend/.env의 값을 읽는다. 요청마다 읽으므로 값을 바꿔도 서버를 다시 켜지 않아도 된다."""

import secrets
from pathlib import Path
from urllib.parse import unquote

from dotenv import dotenv_values

BACKEND = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND / ".env"
# IP_HASH_SECRET이 없을 때만 쓰는 임시 값 (서버를 켤 때마다 바뀐다)
_FALLBACK_SECRET = secrets.token_hex(32)


def get(name: str) -> str:
    return (dotenv_values(ENV_FILE).get(name) or "").strip()


def tour_api_key() -> str:
    key = get("TOUR_API_KEY")
    return unquote(key) if "%" in key else key


def ip_hash_secret() -> str:
    return get("IP_HASH_SECRET") or _FALLBACK_SECRET
