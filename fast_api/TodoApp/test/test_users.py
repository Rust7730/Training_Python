from test.utils import *
from routers.users import get_db, get_current_user
from fastapi import status


app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[get_current_user] = override_get_current_user

def test_return_user(test_user):
    response = client.get("/users")
    assert response.status_code == status.HTTP_200_OK
    assert response.json()['username'] == test_user.username
    assert response.json()['first_name'] == test_user.first_name
    assert response.json()['last_name'] == test_user.last_name
    assert response.json()['email'] == test_user.email
    assert response.json()['phone_number'] == test_user.phone_number
    assert response.json()['role'] == test_user.role


def test_change_password(test_user):
    response = client.put("/users/password", json={
        "password": "testpassword",
        "new_password": "newtestpassword"
    })
    assert response.status_code == status.HTTP_204_NO_CONTENT
    

def test_change_password_wrong_password(test_user):
    response = client.put("/users/password", json={
        "password": "wrongpassword",
        "new_password": "newtestpassword"
    })
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json() == {"detail": "Error on password change"}

def test_change_phone_number(test_user):
    response = client.put("/users/phone_number/0987654321")
    assert response.status_code == status.HTTP_204_NO_CONTENT