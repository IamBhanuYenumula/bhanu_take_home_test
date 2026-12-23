from pydantic import BaseModel

class ArticleUser(BaseModel):
  about: str | None = None

class Article(BaseModel):
  title: str | None = None
  story_title: str | None = None

class Page[T](BaseModel):
  page: int
  per_page: int
  total: int
  total_pages: int
  data: list[T]

class ErrorResponse(BaseModel):
  detail: str