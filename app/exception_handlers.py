from fastapi import (
    HTTPException,
    Request,
)
from fastapi.responses import (
    JSONResponse,
    RedirectResponse,
)
from fastapi.templating import (
    Jinja2Templates,
)

from app.data_security import (
    get_user_id_from_token,
)
from app.db import (
    SessionLocal,
)
from app.models.users import (
    User,
)
from app.services.auth_services import (
    SESSION_COOKIE_NAME,
    clear_session_cookie,
)

templates = Jinja2Templates(directory="app/templates")


def _wants_json(request: Request) -> bool:
    accept = request.headers.get("accept", "")
    return "application/json" in accept or request.url.path.startswith("/api")


def _get_optional_user(request: Request) -> User | None:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    user_id = get_user_id_from_token(token) if token else None
    if user_id is None:
        return None

    with SessionLocal() as db:
        user = db.get(User, user_id)
        return user if user is not None and user.is_active else None


async def http_exception_handler(request: Request, exception: HTTPException):
    if _wants_json(request):
        return JSONResponse(
            status_code=exception.status_code,
            content={"detail": exception.detail},
        )

    if exception.status_code == 401:
        response = RedirectResponse("/analytics_sistem/login", status_code=303)
        clear_session_cookie(response)
        return response

    if exception.status_code == 403:
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={
                "status_code": 403,
                "title": "Доступ запрещён",
                "detail": exception.detail,
                "current_user": _get_optional_user(request),
            },
            status_code=403,
        )

    return JSONResponse(
        status_code=exception.status_code,
        content={"detail": exception.detail},
    )
