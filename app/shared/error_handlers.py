"""Global exception handlers — unified error response structure.

Per system-config-ops-doc-part2.md §7:
All errors return {error: {code, message, request_id}}.
"""

import traceback
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse

from app.domain.exceptions.base import DomainError
from app.shared.logger import get_logger

logger = get_logger(__name__)

# Mapping from DomainError code → HTTP status
CODE_TO_HTTP = {
    "UNAUTHORIZED": 401,
    "FORBIDDEN": 401,
    "USER_NOT_FOUND": 404,
    "USER_ALREADY_EXISTS": 409,
    "EXPERT_NOT_FOUND": 404,
    "EXPERT_ALREADY_EXISTS": 409,
    "DISCUSSION_NOT_FOUND": 404,
    "SEAT_NOT_FOUND": 404,
    "SEAT_CONFLICT": 409,
    "INVALID_STATUS_TRANSITION": 400,
    "MESSAGE_NOT_FOUND": 404,
    "ANALYSIS_EVENT_NOT_FOUND": 404,
    "SUMMARY_NOT_FOUND": 404,
}


def _get_request_id(request: Request) -> str:
    """Extract request_id from request state (set by RequestIDMiddleware)."""
    return getattr(request.state, "request_id", str(uuid.uuid4()))


def _error_response(code: str, message: str, request_id: str, status: int) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code.lower(),
                "message": message,
                "request_id": request_id,
            }
        },
    )


async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    """Map domain exceptions to unified error responses."""
    request_id = _get_request_id(request)
    http_status = CODE_TO_HTTP.get(exc.code, 400)
    logger.warning(
        f"event=domain_error code={exc.code} message={exc.message} "
        f"request_id={request_id}"
    )
    return _error_response(exc.code, exc.message, request_id, http_status)


async def validation_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle Pydantic RequestValidationError → 422 unified format."""
    request_id = _get_request_id(request)
    return _error_response("validation_error", str(exc), request_id, 422)


async def http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle FastAPI HTTPException."""
    from fastapi import HTTPException as FastAPIHTTPException

    if isinstance(exc, FastAPIHTTPException):
        request_id = _get_request_id(request)
        code_map = {
            401: "invalid_credentials",
            403: "insufficient_permission",
            404: "not_found",
            409: "conflict",
            422: "validation_error",
        }
        code = code_map.get(exc.status_code, "error")
        return _error_response(code, str(exc.detail), request_id, exc.status_code)

    # Unhandled: fall through to generic
    return await generic_exception_handler(request, exc)


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all for unhandled exceptions → 500."""
    request_id = _get_request_id(request)
    logger.error(
        f"event=internal_server_error error={exc} "
        f"request_id={request_id} traceback={traceback.format_exc()}"
    )
    return _error_response("internal_server_error", "Internal server error", request_id, 500)
