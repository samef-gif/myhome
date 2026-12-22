"""backend/.env의 값을 읽는다. 요청마다 읽으므로 값을 바꿔도 서버를 다시 켜지 않아도 된다."""

import os
import secrets
from pathlib import Path
from urllib.parse import unquote

from dotenv import dotenv_values

BACKEND = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND / ".env"
# IP_HASH_SECRET이 없을 때만 쓰는 임시 값 (서버를 켤 때마다 바뀐다).
# Workers는 시작할 때 무작위 값을 만들 수 없어서 처음 필요할 때 만든다.
_fallback_secret = ""


try:  # Cloudflare Workers에서만 있는 모듈. 비밀 값이 여기에 들어온다.
    from workers import env as _worker_env
except ImportError:
    _worker_env = None
ON_WORKERS = _worker_env is not None


def get(name: str) -> str:
    value = dotenv_values(ENV_FILE).get(name) or getattr(_worker_env, name, None) or os.environ.get(name)
    return str(value or "").strip()


def tour_api_key() -> str:
    key = get("TOUR_API_KEY")
    return unquote(key) if "%" in key else key


def ip_hash_secret() -> str:
    global _fallback_secret
    if value := get("IP_HASH_SECRET"):
        return value
    _fallback_secret = _fallback_secret or secrets.token_hex(32)
    return _fallback_secret
