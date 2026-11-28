from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.errors import register_error_handlers
from app.api.v1.admin.router import ADMIN_ROUTER
from app.api.v1.auth_session.router import AUTH_SESSION_ROUTER
from app.api.v1.auth_tokens.router import AUTH_TOKENS_ROUTER
from app.api.v1.drought.router import DROUGHT_ROUTER
from app.api.v1.rainfall.router import RAINFALL_ROUTER
from app.core.config import settings
from app.core.docs import register_docs

app = FastAPI(title=settings.NAME, docs_url=None)

app.mount("/static", StaticFiles(directory="static"), name="static")
register_docs(app)
register_error_handlers(app)

app.include_router(AUTH_SESSION_ROUTER)
app.include_router(RAINFALL_ROUTER)
app.include_router(DROUGHT_ROUTER)
app.include_router(ADMIN_ROUTER)
app.include_router(AUTH_TOKENS_ROUTER)


@app.get("/")
def start() -> str:
    return "Starting..."
