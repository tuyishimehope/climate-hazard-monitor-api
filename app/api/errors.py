from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.service.archive.service import ArchiveNotLoadedError


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ArchiveNotLoadedError)
    async def archive_not_loaded(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": str(exc)},
        )
