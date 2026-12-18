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
from app.routers.autorisation import (
    router as auth_router,
)
from app.routers.pages import (
    router as pages_router,
)

BASE_DIR =Path(__file__).resolve().parent

app = FastAPI()
app.add_exception_handler(HTTPException, http_exception_handler)
app.include_router(pages_router)
app.include_router(auth_router)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static",
)