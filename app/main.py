from fastapi import FastAPI, Request
from contextlib import asynccontextmanager
import httpx, logging
from app.config import API_BASE_URL, API_TIMEOUT
from app.exceptions import (
                            UpstreamError,
                            UpsteamResponseError,
                            UpstreamStatusError,
                            UpstreamTimeoutError
                            )
from fastapi.responses import JSONResponse
@asynccontextmanager
async def lifespan(app: FastAPI):
  async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=API_TIMEOUT) as client:
    app.state.httpx_client = client
    yield
logger = logging.getLogger(__name__)

app = FastAPI(title="Author_History_API", lifespan=lifespan)


@app.get("/")
def author():
  greet = "Hello"
  return greet

@app.exception_handler(UpstreamError)
async def handle_upstream_error(request: Request, exc:UpstreamError) -> JSONResponse:
  logger.warning("%s %r failed", request.method, request.url.path, exc_info=exc)
  status_code = 504 if isinstance(exc,UpstreamTimeoutError) else 502 
  return JSONResponse (status_code=status_code, content= {"detail": str(exc)})
