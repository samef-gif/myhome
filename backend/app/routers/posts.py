import re
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile

from .. import images, security
from ..db import Conflict, get_db
from ..schemas import Body, CommentIn, LikeIn, NewPassword, Nickname, PasswordIn, PostEdit, Title

router = APIRouter(prefix="/api", tags=["posts"])

# password_hash와 ip_hash는 응답에 절대 넣지 않는다.
POST_FIELDS = "id,contentid,nickname,title,body,like_count,created_at,updated_at,places(title)"
COMMENT_FIELDS = "id,post_id,nickname,body,created_at"
PAGE_SIZE = 20


def visible_post(db, post_id: int, fields: str = "id") -> dict:
    rows = db.select("posts", {"select": fields, "id": f"eq.{post_id}", "status": "eq.visible"})
    if not rows:
        raise HTTPException(404, "없는 글이에요.")
    return rows[0]


def search_filter(q: str) -> str:
    # 와일드카드는 빼고, 따옴표로 감싸 조건 문법으로 해석되지 않게 한다.
    word = re.sub(r"[*%_]", "", q).strip().replace("\\", "\\\\").replace('"', '\\"')
    return f'(title.ilike."*{word}*",body.ilike."*{word}*")' if word else ""


@router.get("/posts")
def list_posts(
    contentid: str = "",
    q: str = Query("", max_length=50),
    sort: Literal["new", "likes"] = "new",
    page: int = Query(1, ge=1, le=1000),
    db=Depends(get_db),
):
    params = {
        "select": "id,contentid,nickname,title,like_count,created_at,places(title),comments(count),post_images(count)",
        "status": "eq.visible",
        "comments.status": "eq.visible",
        "order": "created_at.desc" if sort == "new" else "like_count.desc,created_at.desc",
        "limit": PAGE_SIZE,
        "offset": (page - 1) * PAGE_SIZE,
    }
    if contentid:
        params["contentid"] = f"eq.{contentid}"
    if condition := search_filter(q):
        params["or"] = condition
    rows, total = db.page("posts", params)
    for row in rows:
        row["place_title"] = (row.pop("places", None) or {}).get("title", "")
        row["comment_count"] = (row.pop("comments", None) or [{"count": 0}])[0]["count"]
        row["image_count"] = (row.pop("post_images", None) or [{"count": 0}])[0]["count"]
    return {"items": rows, "total": total, "page_size": PAGE_SIZE}


@router.post("/posts", status_code=201)
def create_post(
    request: Request,
    title: Annotated[Title, Form()],
    body: Annotated[Body, Form()],
    password: Annotated[NewPassword, Form()],
    nickname: Annotated[Nickname, Form()] = "",
    contentid: Annotated[str, Form(max_length=20)] = "",
    files: Annotated[list[UploadFile], File()] = [],
    db=Depends(get_db),
):
    if contentid and not db.select("places", {"select": "contentid", "contentid": f"eq.{contentid}"}):
        raise HTTPException(400, "DB에 없는 관광지예요.")
    prepared = images.prepare(files)
    ip = security.ip_hash(request)
    security.limiter.check(f"post:{ip}", 1, 60)
    post = db.insert("posts", {
        "contentid": contentid or None,
        "nickname": nickname or "익명",
        "title": title,
        "body": body,
        "password_hash": security.hash_password(password),
        "ip_hash": ip,
    })[0]
    try:
        images.upload(db, post["id"], prepared)
    except Exception:
        # 사진을 못 올리면 반쪽짜리 글을 남기지 않는다.
        images.remove_all(db, post["id"])
        db.delete("posts", {"id": f"eq.{post['id']}"})
        security.limiter.clear(f"post:{ip}")
        raise
    return {"id": post["id"]}


@router.get("/posts/{post_id}")
def get_post(post_id: int, visitor_id: UUID | None = None, db=Depends(get_db)):
    post = visible_post(db, post_id, POST_FIELDS)
    post["place_title"] = (post.pop("places", None) or {}).get("title", "")
    post["comments"] = db.select("comments", {
        "select": COMMENT_FIELDS, "post_id": f"eq.{post_id}", "status": "eq.visible", "order": "created_at.asc",
    })
    paths = db.select("post_images", {"select": "path", "post_id": f"eq.{post_id}", "order": "id.asc"})
    post["images"] = [db.signed_url(r["path"]) for r in paths]
    post["liked"] = bool(visitor_id) and bool(db.select(
        "post_likes", {"select": "post_id", "post_id": f"eq.{post_id}", "visitor_id": f"eq.{visitor_id}"}
    ))
    return post


@router.patch("/posts/{post_id}")
def edit_post(post_id: int, data: PostEdit, db=Depends(get_db)):
    post = visible_post(db, post_id, "id,password_hash")
    security.check_password(data.password, post["password_hash"], f"post:{post_id}")
    db.update("posts", {"id": f"eq.{post_id}"}, {
        "nickname": data.nickname or "익명", "title": data.title, "body": data.body, "updated_at": "now()",
    })
    return {"ok": True}


@router.post("/posts/{post_id}/delete")
def delete_post(post_id: int, data: PasswordIn, db=Depends(get_db)):
    post = visible_post(db, post_id, "id,password_hash")
    security.check_password(data.password, post["password_hash"], f"post:{post_id}")
    db.update("posts", {"id": f"eq.{post_id}"}, {"status": "deleted"})
    images.remove_all(db, post_id)
    return {"ok": True}


@router.post("/posts/{post_id}/like")
def toggle_like(post_id: int, data: LikeIn, db=Depends(get_db)):
    visible_post(db, post_id)
    mine = {"post_id": f"eq.{post_id}", "visitor_id": f"eq.{data.visitor_id}"}
    liked = not db.delete("post_likes", mine)
    if liked:
        try:
            db.insert("post_likes", {"post_id": post_id, "visitor_id": str(data.visitor_id)})
        except Conflict:
            pass
    return {"liked": liked, "like_count": visible_post(db, post_id, "like_count")["like_count"]}


@router.post("/posts/{post_id}/comments", status_code=201)
def create_comment(post_id: int, data: CommentIn, request: Request, db=Depends(get_db)):
    visible_post(db, post_id)
    ip = security.ip_hash(request)
    security.limiter.check(f"comment:{ip}", 5, 60)
    row = db.insert("comments", {
        "post_id": post_id,
        "nickname": data.nickname or "익명",
        "body": data.body,
        "password_hash": security.hash_password(data.password),
        "ip_hash": ip,
    })[0]
    return {"id": row["id"]}


@router.post("/comments/{comment_id}/delete")
def delete_comment(comment_id: int, data: PasswordIn, db=Depends(get_db)):
    rows = db.select("comments", {"select": "id,password_hash", "id": f"eq.{comment_id}", "status": "eq.visible"})
    if not rows:
        raise HTTPException(404, "없는 댓글이에요.")
    security.check_password(data.password, rows[0]["password_hash"], f"comment:{comment_id}")
    db.update("comments", {"id": f"eq.{comment_id}"}, {"status": "deleted"})
    return {"ok": True}
