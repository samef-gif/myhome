"""Supabase의 REST(PostgREST)와 Storage를 호출한다. 비밀 키는 서버에서만 쓴다."""

import httpx
from fastapi import HTTPException

from . import config, outbound

BUCKET = "post-images"


class Conflict(Exception):
    """이미 있는 값을 다시 넣으려 함."""


class Supabase:
    def __init__(self, url: str, key: str):
        self.url = url.rstrip("/")
        headers = {"apikey": key}
        # 예전 형식의 service_role 키(JWT)는 Authorization 헤더도 필요하다.
        if key.startswith("eyJ"):
            headers["Authorization"] = f"Bearer {key}"
        self.http = outbound.client(headers=headers)

    def _send(self, method: str, path: str, **kwargs) -> httpx.Response:
        try:
            res = self.http.request(method, self.url + path, **kwargs)
        except httpx.HTTPError as e:
            raise HTTPException(502, f"Supabase에 연결하지 못했습니다 ({type(e).__name__})") from None
        if res.status_code == 409:
            raise Conflict
        if res.status_code >= 400 and res.status_code != 416:
            try:
                code = res.json().get("code", "")
            except ValueError:
                code = ""
            raise HTTPException(502, f"Supabase 오류 (HTTP {res.status_code} {code})".strip())
        return res

    def select(self, table: str, params: dict) -> list:
        res = self._send("GET", f"/rest/v1/{table}", params=params)
        return [] if res.status_code == 416 else res.json()

    def page(self, table: str, params: dict) -> tuple[list, int]:
        res = self._send("GET", f"/rest/v1/{table}", params=params, headers={"Prefer": "count=exact"})
        total = res.headers.get("content-range", "*/0").split("/")[-1]
        rows = [] if res.status_code == 416 else res.json()
        return rows, int(total) if total.isdigit() else len(rows)

    def insert(self, table: str, rows, upsert_on: str = "") -> list:
        prefer, params = "return=representation", {}
        if upsert_on:
            prefer += ",resolution=merge-duplicates"
            params["on_conflict"] = upsert_on
        return self._send("POST", f"/rest/v1/{table}", json=rows, params=params, headers={"Prefer": prefer}).json()

    def update(self, table: str, filters: dict, values: dict) -> list:
        return self._send(
            "PATCH", f"/rest/v1/{table}", params=filters, json=values, headers={"Prefer": "return=representation"}
        ).json()

    def delete(self, table: str, filters: dict) -> list:
        return self._send(
            "DELETE", f"/rest/v1/{table}", params=filters, headers={"Prefer": "return=representation"}
        ).json()

    def upload(self, path: str, data: bytes, content_type: str) -> None:
        self._send("POST", f"/storage/v1/object/{BUCKET}/{path}", content=data, headers={"Content-Type": content_type})

    def signed_url(self, path: str, seconds: int = 3600) -> str:
        res = self._send("POST", f"/storage/v1/object/sign/{BUCKET}/{path}", json={"expiresIn": seconds})
        return f"{self.url}/storage/v1{res.json()['signedURL']}"

    def remove_files(self, paths: list[str]) -> None:
        if paths:
            self._send("DELETE", f"/storage/v1/object/{BUCKET}", json={"prefixes": paths})


_client: tuple[tuple[str, str], Supabase] | None = None


def optional_db() -> Supabase | None:
    """Supabase 설정이 없으면 None."""
    global _client
    settings = (config.get("SUPABASE_URL"), config.get("SUPABASE_SECRET_KEY"))
    if not all(settings):
        return None
    if _client is None or _client[0] != settings:
        _client = (settings, Supabase(*settings))
    return _client[1]


def get_db() -> Supabase:
    db = optional_db()
    if db is None:
        raise HTTPException(503, "Supabase가 설정되지 않았습니다. backend/.env를 확인해 주세요.")
    return db
