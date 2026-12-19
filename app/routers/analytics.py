from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates

from app.analytics.service import METHODS, get_analytics, get_filter_options
from app.dependencies import require_role
from app.models.users import User
from app.roles import ROLE_IDS, Role

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def _clean(value: str | None) -> str | None:
    return value if value else None


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Неверный формат даты: {value}") from exc


@router.get("/analytics_sistem/analytics")
def analytics_page(
    request: Request,
    current_user: User = Depends(require_role(Role.MANAGER)),
):
    return templates.TemplateResponse(
        request=request,
        name="analytics.html",
        context={
            "role": ROLE_IDS[current_user.role],
            "current_user": current_user,
            "options": get_filter_options(),
        },
    )


@router.get("/analytics_sistem/api/analytics")
def analytics_data(
    method: str = "binary_search",
    date_from: str | None = None,
    date_to: str | None = None,
    region: str | None = None,
    item_type: str | None = None,
    sales_channel: str | None = None,
    country: str | None = None,
    group_by: str = "country",
    sub_from: str | None = None,
    sub_to: str | None = None,
    n_resamples: int = 500,
    top_n: int = 10,
    current_user: User = Depends(require_role(Role.MANAGER)),
):
    if method not in METHODS:
        raise HTTPException(status_code=400, detail=f"Неизвестный метод: {method}")

    result = get_analytics(
        method=method,
        date_from=_parse_date(date_from),
        date_to=_parse_date(date_to),
        region=_clean(region),
        item_type=_clean(item_type),
        sales_channel=_clean(sales_channel),
        country=_clean(country),
        group_by=group_by,
        sub_from=_parse_date(sub_from),
        sub_to=_parse_date(sub_to),
        n_resamples=n_resamples,
        top_n=top_n,
    )
    return JSONResponse(content=result)
