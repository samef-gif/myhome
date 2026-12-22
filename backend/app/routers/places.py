from fastapi import APIRouter

from .. import places

router = APIRouter(prefix="/api/places", tags=["places"])


@router.get("")
def list_places():
    return places.all_places()


@router.get("/{contentid}")
def get_place(contentid: str):
    return {"contentid": contentid, "overview": places.overview(contentid)}
