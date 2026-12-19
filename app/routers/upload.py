from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import require_role
from app.models.users import User
from app.roles import Role
from app.services.upload_service import process_csv_upload

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/analytics_sistem/upload")
def upload_page(
    request: Request,
    current_user: User = Depends(require_role(Role.ADMIN)),
):
    return templates.TemplateResponse(
        request=request,
        name="upload.html",
        context={"result": None, "error": None, "current_user": current_user},
    )


@router.post("/analytics_sistem/upload")
async def upload_csv(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    filename = file.filename or ""
    if not filename.lower().endswith(".csv"):
        return templates.TemplateResponse(
            request=request,
            name="upload.html",
            context={
                "result": None,
                "error": "Выберите файл в формате .csv",
                "current_user": current_user,
            },
            status_code=400,
        )

    content = await file.read()
    if not content:
        return templates.TemplateResponse(
            request=request,
            name="upload.html",
            context={
                "result": None,
                "error": "Файл пустой",
                "current_user": current_user,
            },
            status_code=400,
        )

    try:
        result = process_csv_upload(db, content)
    except ValueError as exc:
        return templates.TemplateResponse(
            request=request,
            name="upload.html",
            context={"result": None, "error": str(exc), "current_user": current_user},
            status_code=400,
        )

    return templates.TemplateResponse(
        request=request,
        name="upload.html",
        context={"result": result, "error": None, "current_user": current_user},
    )
