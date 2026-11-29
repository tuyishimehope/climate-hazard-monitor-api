from typing import Any

from starlette.responses import Response
from starlette.staticfiles import StaticFiles

# Browsers re-check files on every load. Unchanged files cost a 304 with no
# body, and a deploy is never hidden behind a cached app.js.
NO_CACHE = {"Cache-Control": "no-cache"}


class RevalidatedStaticFiles(StaticFiles):
    def file_response(self, *args: Any, **kwargs: Any) -> Response:
        response = super().file_response(*args, **kwargs)
        response.headers.update(NO_CACHE)
        return response
