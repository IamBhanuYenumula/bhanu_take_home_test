"""Dependency injection: connects the route, service and client"""
from fastapi import Request, Depends
from typing import Annotated
from app.clients.hackerrank import HackerRankClient

# These functions are async because they never block. FastAPI would run a plain 'def'
# in the thread pool, where it could wait behind slow requests.

async def get_hackerrank_client(request: Request) -> HackerRankClient:
  """Build a client for this request, using the shared HTTPX client."""
  # The shared HTTPX client was created once at startup, in app/main.py.
  httpx_client = request.app.state.httpx_client
  return HackerRankClient(httpx_client)

HackerRankDep = Annotated[HackerRankClient, Depends(get_hackerrank_client)]


