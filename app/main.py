from fastapi import (
    FastAPI,
    HTTPException,
)
from pathlib import (
    Path,
)
from fastapi.staticfiles import (
    StaticFiles,
)

from app.exception_handlers import (
    http_exception_handler,
)
from app.routers.analytics import (
    router as analytics_router,
)
from app.routers.autorisation import (
    router as auth_router,
)
from app.routers.orders import (
    router as orders_router,
)
from app.routers.pages import (
    router as pages_router,
)
from app.routers.upload import (
    router as upload_router,
)

BASE_DIR =Path(__file__).resolve().parent

app = FastAPI()

app.add_exception_handler(HTTPException, http_exception_handler)

app.include_router(pages_router)
app.include_router(auth_router)
app.include_router(analytics_router)
app.include_router(orders_router)
app.include_router(upload_router)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static",
)