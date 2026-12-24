import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_history_service
from app.main import app


class FakeService:
    def __init__(self):
        self.authors = []

    def get_author_history(self, author):
        self.authors.append(author)
        return ["Java dev", "T"]


@pytest.fixture
def service():
    fake = FakeService()
    app.dependency_overrides[get_history_service] = lambda: fake
    yield fake
    app.dependency_overrides.clear()


def test_returns_the_history_from_the_service(service):
    response = TestClient(app).get("/author/John_Doe-1/history")

    assert response.status_code == 200
    assert response.json() == ["Java dev", "T"]
    assert service.authors == ["John_Doe-1"]


@pytest.mark.parametrize("author", ["a b", "x" * 51], ids=["bad character", "too long"])
def test_invalid_authors_are_rejected_before_the_service(service, author):
    response = TestClient(app).get(f"/author/{author}/history")

    assert response.status_code == 422
    assert response.json() == {
        "detail": "Author name can only contain letters, digits, - and _ "
        "(up to 50 characters)."
    }
    assert service.authors == []
