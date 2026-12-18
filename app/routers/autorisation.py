from fastapi import (
    APIRouter,
    Depends,
    Form,
    Request,
)
from fastapi.responses import (
    RedirectResponse,
)
from fastapi.templating import (
    Jinja2Templates,
)
from sqlalchemy.orm import (
    Session,
)

from app.db import (
    get_db,
)
from app.services.auth_services import (
    authenticate_user,
    clear_session_cookie,
    set_session_cookie,
)


templates = Jinja2Templates(directory="app/templates")

router = APIRouter()


@router.get("/analytics_sistem/login")
def login_page(request: Request, error: str | None = None):
    error_message = (
        "Неверный логин или пароль" if error == "invalid_credentials" else None
    )
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": error_message},
    )


@router.post("/analytics_sistem/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = authenticate_user(db, username, password)

    if user is None:
        return RedirectResponse(
            url="/analytics_sistem/login?error=invalid_credentials",
            status_code=303,
        )

    response = RedirectResponse("/analytics_sistem/main_page", status_code=303)
    set_session_cookie(response, user.id)

    return response


@router.get("/analytics_sistem/logout")
def logout():
    response = RedirectResponse("/analytics_sistem/login", status_code=303)
    clear_session_cookie(response)
    return response
