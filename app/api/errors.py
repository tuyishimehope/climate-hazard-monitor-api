from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.service.rain_archive.service import ArchiveNotLoadedError


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ArchiveNotLoadedError)
    async def archive_not_loaded(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "detail": f"Rain history for {exc} isn't loaded yet. "
                f"Run: python -m app.jobs.load_rain_archive {exc}"
            },
        )
