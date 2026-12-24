"""Create the FastAPI app and truns exceptions into HTTP responses."""
from fastapi import FastAPI, Request
from contextlib import asynccontextmanager
import httpx
from app.config import API_BASE_URL, API_TIMEOUT,AUTHOR_MAX_LENGTH
from app.exceptions import (
                            UpstreamError,
                            UpstreamResponseError,
                            UpstreamStatusError,
                            UpstreamTimeoutError
                            )
from fastapi.responses import JSONResponse, Response
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler


@asynccontextmanager
async def lifespan(app: FastAPI):
  async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=API_TIMEOUT) as client:
    app.state.httpx_client = client
    yield


app = FastAPI(title="Author_History_API", lifespan=lifespan)

@app.get("/")
def author():
  greet = "Hello"
  return greet

@app.exception_handler(UpstreamError)
async def handle_upstream_error(request: Request, exc:UpstreamError) -> JSONResponse:
  """Turn a HackerRank failure into a 504 for a timeout, otherwise a 502.
  Async, so an error response does not have to wait for a free pool thread."""
  status_code = 504 if isinstance(exc,UpstreamTimeoutError) else 502 
  return JSONResponse (status_code=status_code, content= {"detail": str(exc)})

@app.exception_handler(RequestValidationError)
async def handle_invalid_request(
  request: Request, exc: RequestValidationError
  ) -> Response:

  """Return a clear 422 message when the author name is invalid.
  FastAPI's own message shows the raw regax. Other validation errors keep it."""
  if any(error["loc"] == ("path", "author") for error in exc.errors()):
    message = (
      "Author name can only contain letters, digits, - and _ " f"(up to {AUTHOR_MAX_LENGTH} characters)."
    )
    return JSONResponse(status_code=422, content={"detail": message})
  return await request_validation_exception_handler(request, exc)



