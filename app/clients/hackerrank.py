import httpx
from pydantic import BaseModel, ValidationError

from app.exceptions import (
    UpstreamError,
    UpstreamResponseError,
    UpstreamStatusError,
    UpstreamTimeoutError,
)
from app.schemas import Article, ArticleUser, Page


class HackerRankClient:
    """This is to fetch data from HackerRank API"""

    def __init__(self, httpx_client: httpx.Client) -> None:
        self._http = httpx_client

    def get_article_users(self, username: str, page: int = 1) -> Page[ArticleUser]:
        """Fetch one page of author profiles matching the username."""
        what = f"the author's profile (page {page})"
        return self._get(
            "/article_users", Page[ArticleUser], what, username=username, page=page
        )

    def get_articles(self, author: str, page: int = 1) -> Page[Article]:
        """Fetch one page of the author's articles."""
        what = f"the author's articles (page {page})"
        return self._get("/articles", Page[Article], what, author=author, page=page)

    def _get[T: BaseModel](
        self, path: str, model: type[T], what: str, **params: str | int
    ) -> T:
        """Send a GET request and parse the JSON response into the given model.
        'what' describes the data being fetched, for use in error messages.
        Every failure is raised as an 'UpstreamError' or one of its subclasses."""
        try:
            response = self._http.get(path, params=params)
            response.raise_for_status()
            return model.model_validate_json(response.content)
        except httpx.TimeoutException as exc:
            raise UpstreamTimeoutError(
                f"HackerRank took too long to respond while fetching {what}. "
                "Please try again later."
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise UpstreamStatusError(exc.response.status_code, what) from exc
        except httpx.RequestError as exc:
            raise UpstreamError(
                f"Could not reach HackerRank while fetching {what}. "
                "Please try again later."
            ) from exc
        except ValidationError as exc:
            raise UpstreamResponseError(
                f"HackerRank returned data in an unexpected format while fetching {what}."
            ) from exc
