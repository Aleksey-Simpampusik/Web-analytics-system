from fastapi import (
    APIRouter,
    Request,
)
from starlette.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(
    directory="app/templates"
)

@router.get("/analytics_sistem/main_page")
def main_page(request: Request, role: int = 1):
    return templates.TemplateResponse(
        request=request,
        name="main_page.html",
        context={"role": role}
    )
