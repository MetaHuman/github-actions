"""Tests for Todo endpoints."""

import pytest
from fastapi.testclient import TestClient

from todo_api.main import create_app
from todo_api.models import Todo
from todo_api.repository import InMemoryTodoRepository


def test_list_todos_preserves_order_and_mixed_states(client: TestClient) -> None:
    response = client.get("/todos")

    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "title": "Already done", "completed": True},
        {"id": 2, "title": "Still pending", "completed": False},
    ]


def test_create_todo_defaults_to_incomplete(client: TestClient) -> None:
    response = client.post("/todos", json={"title": "  Ship the starter  "})

    assert response.status_code == 201
    assert response.json() == {
        "id": 3,
        "title": "Ship the starter",
        "completed": False,
    }


def test_create_completed_todo(client: TestClient) -> None:
    response = client.post(
        "/todos",
        json={"title": "Configure pytest", "completed": True},
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": 3,
        "title": "Configure pytest",
        "completed": True,
    }


@pytest.mark.parametrize("title", ["", "   "])
def test_create_todo_rejects_empty_title(client: TestClient, title: str) -> None:
    response = client.post("/todos", json={"title": title})

    assert response.status_code == 422


def test_list_todos_filters_completed_true(client: TestClient) -> None:
    response = client.get("/todos", params={"completed": "true"})

    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "title": "Already done", "completed": True},
    ]


def test_list_todos_filters_completed_false(client: TestClient) -> None:
    response = client.get("/todos", params={"completed": "false"})

    assert response.status_code == 200
    assert response.json() == [
        {"id": 2, "title": "Still pending", "completed": False},
    ]


def test_list_todos_completed_filter_no_matches() -> None:
    repository = InMemoryTodoRepository([Todo(id=1, title="Done", completed=True)])

    with TestClient(create_app(repository)) as client:
        response = client.get("/todos", params={"completed": "false"})

    assert response.status_code == 200
    assert response.json() == []


def test_list_todos_rejects_invalid_completed_value(client: TestClient) -> None:
    response = client.get("/todos", params={"completed": "maybe"})

    assert response.status_code == 422
    assert "detail" in response.json()


def test_list_todos_completed_filter_preserves_order() -> None:
    repository = InMemoryTodoRepository(
        [
            Todo(id=1, title="First", completed=True),
            Todo(id=2, title="Second", completed=False),
            Todo(id=3, title="Third", completed=True),
        ]
    )

    with TestClient(create_app(repository)) as client:
        response = client.get("/todos", params={"completed": "true"})

    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "title": "First", "completed": True},
        {"id": 3, "title": "Third", "completed": True},
    ]
