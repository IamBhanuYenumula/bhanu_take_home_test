import httpx
from app.exceptions import (
                            UpstreamError,
                            UpsteamResponseError,
                            UpstreamStatusError,
                            UpstreamTimeoutError
                            )
from app.schemas import ArticleUser,Article,Page
from pydantic import BaseModel, ValidationError



class HackerRankClient:
  """This is to fetch data from Hacker Ranck API"""

  def __init__(self, httpx_client: httpx.AsyncClient) -> None:
    self._http = httpx_client

  async def get_article_users(self, username: str) -> Page[ArticleUser]:
    return await self._get("/article_users",Page[ArticleUser],username=username)
    
  async def get_articles(self,author:str, page: int = 1) -> Page[Article]:
    return await self._get("/articles",Page[Article], author=author, page=page)

  async def _get[T: BaseModel] (self, path : str, model: type[T], **params: str | int) -> T:
    try:
      response = await self._http.get(path,params=params)
      response.raise_for_status()
      return model.model_validate_json(response.content)
    except httpx.TimeoutException as exc:
          raise UpstreamTimeoutError ("Upstream API timed out") from exc
    except httpx.HTTPStatusError as exc:
        raise UpstreamStatusError(exc.response.status_code) from exc
    except httpx.RequestError as exc:
        raise UpstreamError ("Could not connect upstream API") from exc
    except ValidationError as exc:
        raise UpsteamResponseError ("Upstream API sent Invalid data") from exc 
  
  

  