
from routers.auth import get_current_user
from routers.todos import get_db
from fastapi import status
from models import Todos
from test.utils import *

app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[get_current_user] = override_get_current_user



def test_read_all_autenticated(test_todo):
    response = client.get("/todos")
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == [{"complete": False, "description": "This is a test todo", 
                                "id": 1, 
                                "owner_id": 1, 
                                "priority": 3, 
                                "title": "Test Todo"}]
    

    
def test_read_one_autenticated(test_todo):
        response = client.get("/todos/todo/1")
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {
            "id": 1,
            "title": "Test Todo",
            "description": "This is a test todo",
            "priority": 3,
            "complete": False,
            "owner_id": 1
        }

def test_read_one_not_found(test_todo):
    response = client.get("/todos/todo/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == {"detail": "Todo with id 999 not found"}


def test_create_todo_autenticated(test_todo):
    request_data = {
        "title": "New Todo",
        "description": "This is a new todo",
        "priority": 2,
        "complete": False,
    }
    response = client.post("/todos/todo", json=request_data)
    assert response.status_code == 201

    db= TestingSessionLocal()
    model = db.query(Todos).filter(Todos.id == 2).first()
    assert model.title == request_data.get("title")
    assert model.description == request_data.get("description")
    assert model.priority == request_data.get("priority")
    assert model.complete == request_data.get("complete")

def test_update_todo_autenticated(test_todo):
    request_data = {
        "title": "Updated Todo",
        "description": "This is an updated todo",
        "priority": 1,
        "complete": True,
    }
    response = client.put("/todos/todo/1", json=request_data)
    assert response.status_code == status.HTTP_204_NO_CONTENT

    db= TestingSessionLocal()
    model = db.query(Todos).filter(Todos.id == 1).first()
    assert model.title == "Updated Todo"


def test_update_todo_not_found_(test_todo):
    request_data = {
        "title": "Updated Todo",
        "description": "This is an updated todo",
        "priority": 1,
        "complete": True,
    }
    response = client.put("/todos/todo/999", json=request_data)
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == {"detail": "Todo with id 999 not found"}

def test_delete_todo_autenticated(test_todo):
    response = client.delete("/todos/todo/1")
    assert response.status_code == status.HTTP_204_NO_CONTENT

    db= TestingSessionLocal()
    model = db.query(Todos).filter(Todos.id == 1).first()
    assert model is None

def test_delete_todo_not_found(test_todo):
    response = client.delete("/todos/todo/999")
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == {"detail": "Todo with id 999 not found"}
