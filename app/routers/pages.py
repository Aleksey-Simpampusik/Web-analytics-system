from fastapi import (
    APIRouter,
    Request, Depends,
)
from starlette.templating import Jinja2Templates

from app.dependencies import (
    get_current_user,
)
from app.models.users import (
    User,
)
from app.roles import (
    ROLE_IDS,
)

router = APIRouter()

templates = Jinja2Templates(
    directory="app/templates"
)


@router.get("/analytics_sistem/main_page")
def main_page(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    return templates.TemplateResponse(
        request=request,
        name="main_page.html",
        context={
            "role": ROLE_IDS[current_user.role],
            "current_user": current_user,
        },
    )
