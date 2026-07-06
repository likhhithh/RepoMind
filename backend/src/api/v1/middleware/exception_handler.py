from __future__ import annotations

import traceback
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse

from src.core.exceptions import RepoMindError
from src.core.logging import get_logger

logger = get_logger(__name__)


async def repomind_exception_handler(request: Request, exc: RepoMindError) -> JSONResponse:
    request_id = str(uuid.uuid4())
    logger.warning(
        "RepoMind error",
        error_code=exc.error_code,
        message=exc.message,
        path=str(request.url),
        request_id=request_id,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "message": exc.message,
            "details": exc.details,
            "request_id": request_id,
        },
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id = str(uuid.uuid4())
    logger.error(
        "Unhandled exception",
        path=str(request.url),
        request_id=request_id,
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_ERROR",
            "message": "An unexpected error occurred.",
            "request_id": request_id,
        },
    )
