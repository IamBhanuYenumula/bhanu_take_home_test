import pytest

from app.config import MAX_ATTEMPTS, MAX_PAGES
from app.exceptions import UpstreamError, UpstreamResponseError, UpstreamTimeoutError
from app.schemas import Article, ArticleUser, Page
from app.services.history import HistoryService


class FakeClient:
    def __init__(self, about=None, pages=()):
        self.about = about
        self.pages = pages
        self.requested_pages = []

    def get_article_users(self, username, page=1):
        return page_of([ArticleUser(about=self.about)], total_pages=1)

    def get_articles(self, author, page=1):
        self.requested_pages.append(page)
        items = self.pages[page - 1] if self.pages else []
        if isinstance(items, Exception):
            raise items
        return page_of(items, total_pages=len(self.pages))


def page_of(items, total_pages):
    return Page(
        page=1, per_page=10, total=len(items), total_pages=total_pages, data=items
    )


def get_history(client):
    return HistoryService(client).get_author_history("epaga")


@pytest.fixture(autouse=True)
def sleeps(monkeypatch):
    """Record retry delays instead of waiting, so tests stay fast."""
    delays = []
    monkeypatch.setattr("app.services.history.time.sleep", delays.append)
    return delays


def test_about_comes_first_then_titles_from_every_page_in_order():
    client = FakeClient(
        about="Java dev",
        pages=[[Article(title="B")], [Article(title="A")], [Article(title="C")]],
    )
    assert get_history(client) == ["Java dev", "B", "A", "C"]
    assert client.requested_pages == [1, 2, 3]


@pytest.mark.parametrize("about", [None, ""])
def test_empty_about_is_not_added(about):
    client = FakeClient(about=about, pages=[[Article(title="T")]])
    assert get_history(client) == ["T"]


@pytest.mark.parametrize(
    ("title", "story_title", "expected"),
    [
        ("T", "S", ["T"]),
        (None, "S", ["S"]),
        ("", "S", ["S"]),
        (None, None, []),
        ("", "", []),
    ],
)
def test_title_falls_back_to_story_title(title, story_title, expected):
    client = FakeClient(pages=[[Article(title=title, story_title=story_title)]])
    assert get_history(client) == expected


def test_too_many_pages_is_rejected_before_fetching_them():
    client = FakeClient(pages=[[]] * (MAX_PAGES + 1))
    with pytest.raises(UpstreamResponseError):
        get_history(client)

    assert client.requested_pages == [1]


def test_a_timeout_is_retried_and_then_succeeds():
    class FlakyClient(FakeClient):
        def get_articles(self, author, page=1):
            result = super().get_articles(author, page)
            if len(self.requested_pages) == 1:
                raise UpstreamTimeoutError("slow")
            return result

    client = FlakyClient(pages=[[Article(title="T")]])
    assert get_history(client) == ["T"]
    assert client.requested_pages == [1, 1]


def test_gives_up_after_max_attempts(sleeps):
    client = FakeClient(pages=[UpstreamTimeoutError("slow")])

    with pytest.raises(UpstreamTimeoutError):
        get_history(client)

    assert client.requested_pages == [1] * MAX_ATTEMPTS
    assert sleeps == [0.5, 1.0]


def test_other_errors_are_not_required():
    client = FakeClient(pages=[UpstreamError("down")])

    with pytest.raises(UpstreamError):
        get_history(client)

    assert client.requested_pages == [1]


def test_stops_when_the_whole_request_takes_too_long(monkeypatch):
    now = 0.0
    monkeypatch.setattr("app.services.history.time.monotonic", lambda: now)

    class SlowClient(FakeClient):
        def get_articles(self, author, page=1):
            nonlocal now
            now += 25
            return super().get_articles(author, page)

    client = SlowClient(pages=[[Article(title="T")]] * 5)

    with pytest.raises(UpstreamTimeoutError):
        get_history(client)

    assert client.requested_pages == [1, 2, 3]
