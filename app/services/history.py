"""The service layer: The rules for building an author's history."""

import time
from collections.abc import Callable

from app.clients.hackerrank import HackerRankClient
from app.config import MAX_ATTEMPTS, MAX_PAGES, REQUEST_TIME_LIMIT, RETRY_DELAY
from app.exceptions import UpstreamResponseError, UpstreamTimeoutError
from app.schemas import Page


class HistoryService:
    """Builds an author's history from their profile and articles."""

    def __init__(self, client: HackerRankClient) -> None:
        self._client = client

    def get_author_history(self, author: str) -> list[str]:
        """Return the author's 'about' text followed by their article titles.
        An unknow author gives an empyt list. If any page cannot be fetched, an 'UpstramError' is raised instead of returning a partial history. The same happens if 'REQUEST_TIME_LIMIT' runs out before the last call starts."""

        self._deadline = time.monotonic() + REQUEST_TIME_LIMIT
        history: list[str] = []
        history.extend(self._get_about(author))
        history.extend(self._get_titles(author))
        return history

    def _get_about(self, author: str) -> list[str]:
        """Return the author's 'about' text, or nothing if it is empty."""
        users = self._get_all_pages(self._client.get_article_users, author)
        return [user.about for user in users if user.about]

    def _get_titles(self, author: str) -> list[str]:
        """Return a title for each article.
        Uses 'title' then 'story_title'. An article with neither is skipped."""
        titles: list[str] = []
        for article in self._get_all_pages(self._client.get_articles, author):
            title = article.title or article.story_title
            if title:
                titles.append(title)
        return titles

    def _get_all_pages[T](
        self, get_page: Callable[[str, int], Page[T]], author: str
    ) -> list[T]:
        """Fetch every page, one afte another, and return all their items.
        Raises 'UpstreamResponseError' if there are more than 'MAX_PAGES' pages, so an author too large for the time limit fails at once, not after a long wait"""

        first = self._retry(get_page, author, 1)
        if first.total_pages > MAX_PAGES:
            raise UpstreamResponseError(
                f"This author has too many pages of data to fetch: {first.total_pages:,}"
                f"(The limit is {MAX_PAGES:,})."
            )
        items: list[T] = list(first.data)
        for page in range(2, first.total_pages + 1):
            items.extend(self._retry(get_page, author, page).data)
        return items

    def _retry[T](self, call: Callable[..., T], *args: object) -> T:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            if time.monotonic() >= self._deadline:
                raise UpstreamTimeoutError(
                    "HackerRank took too long to return all of the author's data.Please try again."
                )
            try:
                return call(*args)
            except UpstreamTimeoutError:
                if attempt == MAX_ATTEMPTS:
                    raise
                time.sleep(RETRY_DELAY * 2 ** (attempt - 1))
        raise AssertionError("unreachable")
