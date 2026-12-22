"""비밀번호·IP 해시, 요청 제한, 관리자 확인."""

import hashlib
import hmac
import threading
import time

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Header, HTTPException, Request

from . import config

hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return hasher.hash(password)


def ip_hash(request: Request) -> str:
    # 원본 IP는 저장하지 않는다. X-Forwarded-For는 꾸며 낼 수 있어 믿지 않는다.
    # Workers에서는 Cloudflare가 직접 채우는 CF-Connecting-IP를 쓴다(꾸며 낼 수 없다).
    if config.ON_WORKERS:
        ip = request.headers.get("cf-connecting-ip", "")
    else:
        ip = request.client.host if request.client else ""
    return hmac.new(config.ip_hash_secret().encode(), ip.encode(), hashlib.sha256).hexdigest()


class Limiter:
    """메모리에 두는 요청 제한. 서버를 다시 켜면 초기화된다."""

    def __init__(self):
        self.hits: dict[str, list[float]] = {}
        self.lock = threading.Lock()

    def check(self, key: str, limit: int, seconds: int) -> None:
        now = time.monotonic()
        with self.lock:
            recent = [t for t in self.hits.get(key, []) if now - t < seconds]
            if len(recent) >= limit:
                self.hits[key] = recent
                raise HTTPException(429, "요청이 너무 잦아요. 잠시 뒤에 다시 시도해 주세요.")
            self.hits[key] = [*recent, now]

    def clear(self, key: str) -> None:
        with self.lock:
            self.hits.pop(key, None)


limiter = Limiter()


def check_password(password: str, password_hash: str, target: str) -> None:
    """같은 글에는 10분에 5번까지만 틀릴 수 있다."""
    key = f"password:{target}"
    limiter.check(key, 5, 600)
    try:
        hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        raise HTTPException(403, "비밀번호가 맞지 않아요.") from None
    limiter.clear(key)


def require_admin(authorization: str = Header("")) -> None:
    token = config.get("ADMIN_TOKEN")
    given = authorization.removeprefix("Bearer ").strip()
    if not token or not hmac.compare_digest(given.encode(), token.encode()):
        raise HTTPException(401, "관리자 토큰이 필요합니다.")
