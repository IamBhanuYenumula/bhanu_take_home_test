"""Dependency injection: connects the route, service and client"""

from typing import Annotated

from fastapi import Depends, Request

from app.clients.hackerrank import HackerRankClient
from app.services.history import HistoryService

# These functions are async because they never block. FastAPI would run a plain 'def'
# in the thread pool, where it could wait behind slow requests.


async def get_hackerrank_client(request: Request) -> HackerRankClient:
    """Build a client for this request, using the shared HTTPX client."""
    # The shared HTTPX client was created once at startup, in app/main.py.
    httpx_client = request.app.state.httpx_client
    return HackerRankClient(httpx_client)


HackerRankDep = Annotated[HackerRankClient, Depends(get_hackerrank_client)]


async def get_history_service(client: HackerRankDep) -> HistoryService:
    return HistoryService(client)


HistoryServiceDep = Annotated[HistoryService, Depends(get_history_service)]
