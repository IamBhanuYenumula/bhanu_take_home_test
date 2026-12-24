from typing import Annotated

from fastapi import APIRouter, Path

from app.config import AUTHOR_MAX_LENGTH, AUTHOR_PATTERN
from app.dependencies import HistoryServiceDep
from app.schemas import ErrorResponse

router = APIRouter(prefix="/author", tags=["history"])

Author = Annotated[
    str,
    Path(
        min_length=1,
        max_length=AUTHOR_MAX_LENGTH,
        pattern=AUTHOR_PATTERN,
        description="Username: letters, digits, `-` and `_` only",
        examples=["epaga"],
    ),
]


@router.get(
    "/{author}/history",
    responses={
        422: {"model": ErrorResponse, "description": "The author name is invalid"},
        502: {"model": ErrorResponse, "description": "The upstream API failed"},
        504: {"model": ErrorResponse, "description": "The upstream API timed out"},
    },
)
def get_author_history(author: Author, service: HistoryServiceDep) -> list[str]:
    return service.get_author_history(author)
