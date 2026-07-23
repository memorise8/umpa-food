from http import HTTPStatus

from fastapi.responses import JSONResponse
from starlette.datastructures import Headers
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import Response

from app.errors import ErrorBody, ErrorEnvelope


class ErrorEnvelopeCORSMiddleware(CORSMiddleware):
    def preflight_response(self, request_headers: Headers) -> Response:
        response = super().preflight_response(request_headers)
        if response.status_code < HTTPStatus.BAD_REQUEST:
            return response

        envelope = ErrorEnvelope(
            error=ErrorBody(
                code="CORS_REQUEST_DENIED",
                message="CORS preflight request denied",
                details={"origin": request_headers["origin"]},
            )
        )
        cors_headers = {
            name: value
            for name, value in response.headers.items()
            if name.lower() not in {"content-length", "content-type"}
        }
        return JSONResponse(
            status_code=response.status_code,
            content=envelope.model_dump(),
            headers=cors_headers,
        )
