"""Cloudflare Workers 시작점. 로컬 개발(uvicorn)은 app.main을 그대로 씁니다."""

from workers import asgi

from app.main import app

Default = asgi.entrypoint(app)
