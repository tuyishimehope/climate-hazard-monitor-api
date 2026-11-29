from fastapi import FastAPI
from fastapi.responses import FileResponse

from app.api.errors import register_error_handlers
from app.api.v1.admin.router import ADMIN_ROUTER
from app.api.v1.auth_session.router import AUTH_SESSION_ROUTER
from app.api.v1.auth_tokens.router import AUTH_TOKENS_ROUTER
from app.api.v1.districts.router import DISTRICTS_ROUTER
from app.api.v1.drought.router import DROUGHT_ROUTER
from app.api.v1.flood.router import FLOOD_ROUTER
from app.api.v1.rainfall.router import RAINFALL_ROUTER
from app.core.config import settings
from app.core.docs import register_docs
from app.core.static import NO_CACHE, RevalidatedStaticFiles

app = FastAPI(title=settings.NAME, docs_url=None)

app.mount("/static", RevalidatedStaticFiles(directory="static"), name="static")
register_docs(app)
register_error_handlers(app)

app.include_router(AUTH_SESSION_ROUTER)
app.include_router(RAINFALL_ROUTER)
app.include_router(DROUGHT_ROUTER)
app.include_router(FLOOD_ROUTER)
app.include_router(ADMIN_ROUTER)
app.include_router(AUTH_TOKENS_ROUTER)
app.include_router(DISTRICTS_ROUTER)


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    """The district checkbox page. Its code lives in static/."""
    return FileResponse("static/index.html", headers=NO_CACHE)
