from fastapi import Request, Depends
from typing import Annotated
from app.clients.hackerrank import HackerRankClient

def get_hackerrank_client(request: Request) -> HackerRankClient:
  httpx_client = request.app.state.httpx_client
  return HackerRankClient(httpx_client)

HackerRankDep = Annotated[HackerRankClient, Depends(get_hackerrank_client)]


