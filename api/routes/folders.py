from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from ..db import D1Client
from ..deps import get_db, require_admin, require_user
from ..schemas import FolderCreateIn, FolderListOut, FolderOut, MessageOut
from ..services import folders as service

router = APIRouter(prefix="/folders", tags=["folders"])


@router.get("", response_model=FolderListOut)
def list_folders(
    include_hidden: bool = Query(default=False),
    all_folders: bool = Query(default=False, alias="all"),
    db: D1Client = Depends(get_db),
    user=Depends(require_user),
) -> FolderListOut:
    admin = bool(all_folders and user.role == "admin")
    return service.list_folders(db, user.id, include_hidden, is_admin=admin)


@router.post("", response_model=FolderOut, status_code=status.HTTP_201_CREATED)
def create_folder(
    payload: FolderCreateIn,
    response: Response,
    db: D1Client = Depends(get_db),
    user=Depends(require_user),
) -> FolderOut:
    folder, job_id = service.create_folder(db, user.id, payload)
    response.headers["Location"] = f"/api/v1/jobs/{job_id}"
    response.headers["X-Job-ID"] = job_id
    return folder


@router.get("/{folder_key}", response_model=FolderOut)
def get_folder(
    folder_key: str,
    db: D1Client = Depends(get_db),
    user=Depends(require_user),
) -> FolderOut:
    return service.get_folder(db, user.id, folder_key, is_admin=(user.role == "admin"))


@router.post("/{folder_key}/index", response_model=MessageOut)
def index_folder_as_admin(
    folder_key: str,
    response: Response,
    db: D1Client = Depends(get_db),
    user=Depends(require_admin),
) -> MessageOut:
    """Yöneticiye başka kullanıcıya ait klasörü taramaya alma yetkisi."""
    job_id = service.enqueue_index_any(db, folder_key)
    response.headers["X-Job-ID"] = job_id
    return MessageOut(message="Klasör taramaya alındı.")


@router.delete("/{folder_key}", response_model=MessageOut)
def delete_folder(
    folder_key: str,
    db: D1Client = Depends(get_db),
    user=Depends(require_user),
) -> MessageOut:
    if not service.delete_folder(db, user.id, folder_key):
        from ..errors import NotFound

        raise NotFound("Klasör bulunamadı.")
    return MessageOut(message="Klasör ve indeksi silindi.")
