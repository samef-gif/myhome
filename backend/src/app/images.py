"""첨부 사진을 검사하고 위치 정보(EXIF)를 지운 뒤 Storage에 올린다."""

import io
import uuid

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps

MAX_FILES = 3
MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 40_000_000
FORMATS = {"JPEG": ("jpg", "image/jpeg"), "PNG": ("png", "image/png"), "WEBP": ("webp", "image/webp")}


def clean(data: bytes) -> tuple[bytes, str, str]:
    """이미지인지 확인하고 새로 저장한 (내용, 확장자, 형식)을 돌려준다."""
    try:
        with Image.open(io.BytesIO(data)) as img:
            fmt = img.format
            if fmt not in FORMATS or img.width * img.height > MAX_PIXELS:
                raise HTTPException(400, "JPG·PNG·WEBP 사진만 올릴 수 있어요.")
            fixed = ImageOps.exif_transpose(img)
            fixed.load()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "사진 파일을 읽을 수 없어요.") from None
    if fmt == "JPEG" and fixed.mode not in ("RGB", "L"):
        fixed = fixed.convert("RGB")
    # EXIF 같은 부가 정보가 따라가지 않도록 비운다.
    fixed.info = {}
    out = io.BytesIO()
    fixed.save(out, format=fmt, exif=b"")
    ext, content_type = FORMATS[fmt]
    return out.getvalue(), ext, content_type


def prepare(files: list[UploadFile]) -> list[tuple[bytes, str, str]]:
    """글을 저장하기 전에 모든 파일을 먼저 검사한다."""
    files = [f for f in files if f.filename]
    if len(files) > MAX_FILES:
        raise HTTPException(400, f"사진은 {MAX_FILES}장까지예요.")
    result = []
    for f in files:
        data = f.file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise HTTPException(413, "사진은 한 장에 5MB까지예요.")
        result.append(clean(data))
    return result


def upload(db, post_id: int, prepared: list) -> None:
    for data, ext, content_type in prepared:
        path = f"{post_id}/{uuid.uuid4().hex}.{ext}"
        db.upload(path, data, content_type)
        db.insert("post_images", {"post_id": post_id, "path": path})


def remove_all(db, post_id: int) -> None:
    rows = db.select("post_images", {"select": "path", "post_id": f"eq.{post_id}"})
    db.remove_files([r["path"] for r in rows])
    db.delete("post_images", {"post_id": f"eq.{post_id}"})
