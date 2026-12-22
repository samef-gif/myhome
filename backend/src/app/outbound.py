"""바깥 서비스(Supabase, 관광공사)를 부를 때 쓰는 httpx 클라이언트.

Cloudflare Workers에서는 파이썬의 소켓 통신이 되지 않아, Workers의 fetch로 보낸다.
"""

import httpx

from . import config

TIMEOUT = 20


class FetchTransport(httpx.BaseTransport):
    def handle_request(self, request: httpx.Request) -> httpx.Response:
        import js
        from pyodide.ffi import run_sync, to_js

        options = {
            "method": request.method,
            "headers": [[k, v] for k, v in request.headers.items() if k.lower() not in ("host", "content-length")],
            "signal": js.AbortSignal.timeout(TIMEOUT * 1000),
        }
        body = request.read()
        if body and request.method not in ("GET", "HEAD"):
            options["body"] = body
        try:
            res = run_sync(js.fetch(str(request.url), to_js(options, dict_converter=js.Object.fromEntries)))
            content = run_sync(res.arrayBuffer()).to_bytes()
        except Exception as e:
            raise httpx.ConnectError(type(e).__name__, request=request) from None
        # fetch가 이미 압축을 풀었으므로 압축 표시는 뺀다.
        headers = [
            (pair[0], pair[1])
            for pair in res.headers.entries()
            if pair[0] not in ("content-encoding", "content-length", "transfer-encoding")
        ]
        return httpx.Response(res.status, headers=headers, content=content, request=request)


def client(**kwargs) -> httpx.Client:
    if config.ON_WORKERS:
        kwargs["transport"] = FetchTransport()
    return httpx.Client(timeout=TIMEOUT, **kwargs)
