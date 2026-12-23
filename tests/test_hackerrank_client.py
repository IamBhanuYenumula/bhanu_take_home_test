from app.main import app, handle_upstream_error
from app.dependencies import get_hackerrank_client, HackerRankDep
from fastapi import FastAPI
from fastapi.testclient import TestClient 

import asyncio
import httpx
import pytest

from app.clients.hackerrank import HackerRankClient
from app.exceptions import UpstreamError, UpsteamResponseError, UpstreamStatusError, UpstreamTimeoutError


def fake_client(reply,sent=None):
  """A HackerRank client that gets reply instead of calling the real API"""


  def handler(request):
    if sent is not None:
      sent.append(request)
    if isinstance(reply, Exception):
      raise reply
    return reply

  transport = httpx.MockTransport(handler)
  return HackerRankClient(httpx.AsyncClient(base_url = "http://test", transport=transport))

def page_of(*items, total_pages=1):
  body = {"page": 1, "per_page": 10, "total": len(items), "total_pages": total_pages}
  return httpx.Response(200, json={**body, "data":items})

def test_get_article_user():
  sent=[]
  client = fake_client(page_of({"about": "Java dev"}, {"about": None}), sent)
  result = asyncio.run(client.get_article_users("Bh@/u"))
  assert [user.about for user in result.data] == ["Java dev", None]
  assert sent[0].url.path == "/article_users"
  assert dict(sent[0].url.params) == {"username": "Bh@/u" }

def test_get_articles():
  sent =[]
  reply = page_of(
    {"title": "T","story_title": None},
    {"title": None, "story_title": "S"},
    total_pages=3,
  )
  result = asyncio.run(fake_client(reply, sent).get_articles("test",page=2))
  assert [(a.title, a.story_title) for a in result.data] ==[("T", None), (None, "S")]
  assert result.total_pages == 3
  assert sent[0].url.path == "/articles"
  assert dict(sent[0].url.params) == {"author": "test","page": "2"}


def test_unknown_author_gives_an_empty_page():
  client = fake_client(page_of(total_pages=0))
  result = asyncio.run(client.get_articles("nobody"))

  assert result.data == []
  assert result.total_pages == 0


@pytest.mark.parametrize(("reply", "expected_error"),
                          [
                            (httpx.ReadTimeout("slow"), UpstreamTimeoutError),
                            (httpx.ConnectTimeout("slow"), UpstreamTimeoutError),
                            (httpx.ConnectError("down"), UpstreamError),
                            (httpx.Response(400), UpstreamStatusError),
                            (httpx.Response(500), UpstreamStatusError),
                            (httpx.Response(200, content=b"not json"), UpsteamResponseError),
                            (httpx.Response(200, content=b""), UpsteamResponseError),
                            (httpx.Response(200, json={"page":1}), UpsteamResponseError),
                            (httpx.Response(200, json=[]), UpsteamResponseError),
                          ],
  )
def test_errors(reply,expected_error):
  with pytest.raises(UpstreamError) as caught:
    asyncio.run(fake_client(reply).get_articles("test"))

  assert type(caught.value) is expected_error
  if expected_error is UpstreamStatusError:
    assert caught.value.status_code == reply.status_code

def test_route_can_use_a_fake_client():
  test_app = FastAPI()
  @test_app.get("/total")
  async def total(client: HackerRankDep) -> int:
    return (await client.get_articles("test")).total

  fake = fake_client(page_of({"title": "T"}))
  test_app.dependency_overrides[get_hackerrank_client] = lambda: fake

  assert TestClient(test_app).get("/total").json() ==1

def test_app_setup():
  with TestClient(app):
    client = app.state.httpx_client
    assert str(client.base_url) == "https://jsonmock.hackerrank.com/api/"
    assert not client.is_closed
  assert client.is_closed
  assert app.exception_handlers[UpstreamError] is handle_upstream_error