"""Pydantic models for HackerRank's data and our error responses."""

from pydantic import BaseModel


class ArticleUser(BaseModel):
    """An author's profile. Only the field we use in declared."""

    about: str | None = None


class Article(BaseModel):
    """An article. Either title can be null or empty."""

    title: str | None = None
    story_title: str | None = None


class Page[T](BaseModel):
    """One page of results from HackerRank, holding items of type 'T'."""

    page: int
    per_page: int
    total: int
    total_pages: int
    data: list[T]


class ErrorResponse(BaseModel):
    """The body of every error response we document."""

    detail: str
