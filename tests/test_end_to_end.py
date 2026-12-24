import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import API_BASE_URL
from app.main import app

ARTICLE_PAGES = {
    "1": [
        {"title": "First", "story_title": "Ignored"},
        {"title": None, "story_title": "From story"},
    ],
    "2": [
        {"title": "", "story_title": None},
        {"title": "Last", "story_title": None},
    ],
}


@pytest.fixture
def use_upstream(monkeypatch):
    monkeypatch.setattr("app.services.history.time.sleep", lambda seconds: None)
    with TestClient(app) as client:

        def install(handler):
            app.state.httpx_client = httpx.Client(
                base_url=API_BASE_URL, transport=httpx.MockTransport(handler)
            )
            return client

        yield install


def reply(data, total_pages):
    body = {"page": 1, "per_page": 2, "total": len(data), "total_pages": total_pages}
    return httpx.Response(200, json={**body, "data": data})


def upstream(request):
    params = dict(request.url.params)
    if request.url.path == "/api/article_users":
        assert params == {"username": "epaga", "page": "1"}
        return reply([{"about": "Java dev"}], total_pages=1)
    assert request.url.path == "/api/articles"
    assert params["author"] == "epaga"
    return reply(ARTICLE_PAGES[params["page"]], total_pages=2)


def test_author_history(use_upstream):
    response = use_upstream(upstream).get("/author/epaga/history")

    assert response.status_code == 200
    assert response.json() == ["Java dev", "First", "From story", "Last"]


def test_unknown_author_return_an_empty_list(use_upstream):
    client = use_upstream(lambda request: reply([], total_pages=0))
    response = client.get("/author/nobody/history")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    ("failure", "status", "message"),
    [
        (
            httpx.ReadTimeout("slow"),
            504,
            (
                "HackerRank took too long to respond while fetching {what}. "
                "Please try again later."
            ),
        ),
        (
            httpx.ConnectError("down"),
            502,
            (
                "Could not reach HackerRank while fetching {what}. "
                "Please try again later."
            ),
        ),
        (
            httpx.Response(500),
            502,
            "HackerRank returned an error (HTTP 500) while fetching {what}.",
        ),
        (
            httpx.Response(200, content=b"not json"),
            502,
            "HackerRank returned data in an unexpected format while fetching {what}.",
        ),
    ],
    ids=["timeout", "connection", "error status", "bad data"],
)
def test_failure_on_a_later_page_fails_the_request(
    use_upstream, failure, status, message
):
    def handler(request):
        if request.url.params["page"] != "2":
            return upstream(request)
        if isinstance(failure, Exception):
            raise failure
        return failure

    response = use_upstream(handler).get("/author/epaga/history")
    assert response.status_code == status
    what = "the author's articles (page 2)"
    assert response.json() == {"detail": message.format(what=what)}
