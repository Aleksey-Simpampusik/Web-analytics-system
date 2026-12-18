from fastapi import (
    FastAPI,
)
from pathlib import (
    Path,
)
from fastapi.staticfiles import (
    StaticFiles,
)

from app.routers.pages import (
    router as pages_router,
)

BASE_DIR =Path(__file__).resolve().parent

app = FastAPI()
app.include_router(pages_router)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static",
)