"""DB를 메모리 가짜로 바꿔 서버의 규칙을 확인한다. 트리거(좋아요 수·자동 숨김)는 실제 DB에서 확인한다."""

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import config, images
from app.db import get_db
from app.main import app
from app.security import limiter


class FakeDB:
    def __init__(self):
        self.tables = {t: [] for t in ["places", "posts", "comments", "post_images", "post_likes", "reports"]}
        self.files = {}
        self.next_id = 0

    def _match(self, row, params):
        return all(
            str(row.get(k)) == v[3:]
            for k, v in params.items()
            if "." not in k and isinstance(v, str) and v.startswith("eq.")
        )

    def select(self, table, params):
        fields = params.get("select", "").split(",")
        return [{k: v for k, v in r.items() if k in fields} for r in self.tables[table] if self._match(r, params)]

    def page(self, table, params):
        rows = self.select(table, params)
        return rows, len(rows)

    def insert(self, table, row, upsert_on=""):
        self.next_id += 1
        new = {"id": self.next_id, "status": "visible", "like_count": 0, "created_at": "now", **row}
        self.tables[table].append(new)
        return [new]

    def update(self, table, filters, values):
        rows = [r for r in self.tables[table] if self._match(r, filters)]
        for r in rows:
            r.update(values)
        return rows

    def delete(self, table, filters):
        gone = [r for r in self.tables[table] if self._match(r, filters)]
        self.tables[table] = [r for r in self.tables[table] if r not in gone]
        return gone

    def upload(self, path, data, content_type):
        self.files[path] = data

    def signed_url(self, path):
        return f"https://example.test/{path}"

    def remove_files(self, paths):
        for p in paths:
            self.files.pop(p, None)


@pytest.fixture
def db():
    fake = FakeDB()
    app.dependency_overrides[get_db] = lambda: fake
    limiter.hits.clear()
    yield fake
    app.dependency_overrides.clear()


@pytest.fixture
def client(db):
    return TestClient(app)


POST = {"title": "제목", "body": "본문", "password": "pass1234"}


def png() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (4, 4)).save(out, format="PNG")
    return out.getvalue()


def make_post(client, **kwargs) -> int:
    res = client.post("/api/posts", data=POST, **kwargs)
    assert res.status_code == 201, res.text
    return res.json()["id"]


def test_hashes_never_in_responses(client, db):
    post_id = make_post(client)
    client.post(f"/api/posts/{post_id}/comments", json={"body": "댓글", "password": "pass1234"})
    for res in (client.get("/api/posts"), client.get(f"/api/posts/{post_id}")):
        assert "password_hash" not in res.text and "ip_hash" not in res.text
    assert db.tables["posts"][0]["password_hash"].startswith("$argon2")


def test_password_required_to_edit_and_delete(client, db):
    post_id = make_post(client)
    assert client.post(f"/api/posts/{post_id}/delete", json={"password": "wrong"}).status_code == 403
    edit = {"password": "pass1234", "title": "새 제목", "body": "새 본문"}
    assert client.patch(f"/api/posts/{post_id}", json=edit).status_code == 200
    assert client.post(f"/api/posts/{post_id}/delete", json={"password": "pass1234"}).status_code == 200
    assert client.get(f"/api/posts/{post_id}").status_code == 404


def test_password_attempts_are_limited(client):
    post_id = make_post(client)
    codes = [client.post(f"/api/posts/{post_id}/delete", json={"password": "x"}).status_code for _ in range(6)]
    assert codes == [403] * 5 + [429]


def test_one_post_per_minute(client):
    make_post(client)
    assert client.post("/api/posts", data=POST).status_code == 429


def test_bad_input_is_400_and_hides_values(client):
    res = client.post("/api/posts", data={**POST, "password": "abc"})
    assert res.status_code == 400 and "abc" not in res.text


def test_length_limits(client):
    for bad in ({"title": "가" * 101}, {"body": "가" * 2001}, {"nickname": "가" * 21}, {"title": "   "}):
        assert client.post("/api/posts", data={**POST, **bad}).status_code == 400, bad


def test_like_toggles(client):
    post_id = make_post(client)
    body = {"visitor_id": "00000000-0000-4000-8000-000000000001"}
    assert client.post(f"/api/posts/{post_id}/like", json=body).json()["liked"] is True
    assert client.post(f"/api/posts/{post_id}/like", json=body).json()["liked"] is False


def test_image_rules(client, db):
    post_id = make_post(client, files=[("files", ("a.png", png(), "image/png"))])
    assert len(db.files) == 1 and len(client.get(f"/api/posts/{post_id}").json()["images"]) == 1
    limiter.hits.clear()
    not_image = [("files", ("a.png", b"hello", "image/png"))]
    assert client.post("/api/posts", data=POST, files=not_image).status_code == 400
    too_big = [("files", ("a.png", b"0" * (images.MAX_BYTES + 1), "image/png"))]
    assert client.post("/api/posts", data=POST, files=too_big).status_code == 413
    client.post(f"/api/posts/{post_id}/delete", json={"password": "pass1234"})
    assert db.files == {}


def test_exif_is_removed():
    exif = Image.Exif()
    exif[0x010F] = "camera maker"
    out = io.BytesIO()
    Image.new("RGB", (4, 4)).save(out, format="JPEG", exif=exif.tobytes())
    cleaned = images.clean(out.getvalue())[0]
    assert not Image.open(io.BytesIO(cleaned)).getexif()


def test_admin_needs_token(client, monkeypatch):
    monkeypatch.setattr(config, "get", lambda name: "t0ken" if name == "ADMIN_TOKEN" else "")
    assert client.get("/api/admin/reports").status_code == 401
    assert client.get("/api/admin/reports", headers={"Authorization": "Bearer t0ken"}).status_code == 200
