from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
)
from fastapi.responses import (
    RedirectResponse,
)
from fastapi.templating import (
    Jinja2Templates,
)
from pydantic import (
    ValidationError,
)
from sqlalchemy.orm import (
    Session,
)

from app.db import (
    get_db,
)
from app.dependencies import (
    get_current_user,
    require_role,
)
from app.models.users import (
    User,
)
from app.roles import (
    ROLE_IDS, Role,
)
from app.schemas.order import (
    OrderCreate,
    OrderUpdate,
)
from app.services.order_service import (
    create_order,
    delete_order,
    get_form_options,
    get_order_detail,
    get_orders_page,
    update_order,
)

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def _order_to_form_values(order) -> dict:
    return {
        "country_id": str(order.country_id),
        "item_type_id": str(order.item_type_id),
        "order_date": order.order_date.isoformat(),
        "ship_date": order.ship_date.isoformat(),
        "sales_channel": order.sales_channel,
        "order_priority": order.order_priority,
        "units_sold": str(order.units_sold),
        "unit_price": str(order.unit_price),
        "unit_cost": str(order.unit_cost),
    }


@router.get("/analytics_sistem/orders")
def orders_list(
    request: Request,
    page: int = 1,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = get_orders_page(db, page=page)
    return templates.TemplateResponse(
        request=request,
        name="orders_list.html",
        context={
            **data,
            "role": ROLE_IDS[current_user.role],
            "current_user": current_user,
        },
    )


@router.get("/analytics_sistem/orders/new")
def order_new_page(
    request: Request,
    current_user: User = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    return templates.TemplateResponse(
        request=request,
        name="order_form.html",
        context={
            "order": None,
            "options": get_form_options(db),
            "form_values": {},
            "error": None,
            "current_user": current_user,
        },
    )


@router.post("/analytics_sistem/orders/new")
async def order_create(
    request: Request,
    current_user: User = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    form_values = dict(await request.form())
    try:
        data = OrderCreate(**form_values)
    except ValidationError as e:
        return templates.TemplateResponse(
            request=request,
            name="order_form.html",
            context={
                "order": None,
                "options": get_form_options(db),
                "form_values": form_values,
                "error": e,
                "current_user": current_user,
            },
            status_code=400,
        )

    order, error = create_order(db, data)

    if error:
        return templates.TemplateResponse(
            request=request,
            name="order_form.html",
            context={
                "order": None,
                "options": get_form_options(db),
                "form_values": form_values,
                "error": error,
                "current_user": current_user,
            },
            status_code=400,
        )

    return RedirectResponse(f"/analytics_sistem/orders/{order.order_id}", status_code=303)


@router.get("/analytics_sistem/orders/{order_id}")
def order_detail(
    order_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = get_order_detail(db, order_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    order, country, item_type = row
    return templates.TemplateResponse(
        request=request,
        name="order_detail.html",
        context={
            "order": order,
            "country": country,
            "item_type": item_type,
            "role": ROLE_IDS[current_user.role],
            "current_user": current_user,
        },
    )


@router.get("/analytics_sistem/orders/{order_id}/edit")
def order_edit_page(
    order_id: int,
    request: Request,
    current_user: User = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    row = get_order_detail(db, order_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    order = row[0]
    return templates.TemplateResponse(
        request=request,
        name="order_form.html",
        context={
            "order": order,
            "options": get_form_options(db),
            "form_values": _order_to_form_values(order),
            "error": None,
            "current_user": current_user,
        },
    )


@router.post("/analytics_sistem/orders/{order_id}/edit")
async def order_update(
    order_id: int,
    request: Request,
    current_user: User = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    row = get_order_detail(db, order_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    order = row[0]
    form_values = dict(await request.form())
    try:
        data = OrderUpdate(**form_values)
    except ValidationError as e:
        return templates.TemplateResponse(
            request=request,
            name="order_form.html",
            context={
                "order": order,
                "options": get_form_options(db),
                "form_values": form_values,
                "error": e,
                "current_user": current_user,
            },
            status_code=400,
        )

    _, error = update_order(db, order_id, data)
    if error:
        return templates.TemplateResponse(
            request=request,
            name="order_form.html",
            context={
                "order": order,
                "options": get_form_options(db),
                "form_values": form_values,
                "error": error,
                "current_user": current_user,
            },
            status_code=400,
        )

    return RedirectResponse(f"/analytics_sistem/orders/{order_id}", status_code=303)


@router.post("/analytics_sistem/orders/{order_id}/delete")
def order_delete(
    order_id: int,
    current_user: User = Depends(require_role(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    if not delete_order(db, order_id):
        raise HTTPException(status_code=404, detail="Заказ не найден")
    return RedirectResponse("/analytics_sistem/orders", status_code=303)
