from test.utils import *
from routers.auth import get_db, authenticate_user,create_access_token,get_current_user,SECRET_KEY,ALGORITHM
from datetime import timedelta
from jose import jwt
import pytest


app.dependency_overrides[get_db] = override_get_db


def test_authenticate_user(test_user):
    db = TestingSessionLocal()
    authenticated_user = authenticate_user(db,test_user.username, "testpassword")
    assert authenticated_user is not None
    assert authenticated_user.username == test_user.username


    non_authenticated_user = authenticate_user(db, test_user.username, "wrongpassword")
    assert non_authenticated_user is False

    wrong_password_user = authenticate_user(db, "wrongusername", "testpassword")
    assert wrong_password_user is False

def test_create_access_token(test_user):
    username = "testuser"
    user_id = 1
    role = "admin"
    expires_delta = timedelta(days=1)
    access_token = create_access_token(username, user_id, role, expires_delta)

    token = create_access_token(username, user_id, role, expires_delta)

    decoded_token = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM],
                               options={"verify_exp": False})
    assert decoded_token["sub"] == username
    assert decoded_token["id"] == user_id
    assert decoded_token["role"] == role


@pytest.mark.asyncio
async def test_get_current_user_valid_token(test_user):

    encode = {"sub": "testuser", "id": 1, "role": "admin"}
    token = jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)
    user = await get_current_user(token)
    assert user == {"username": "testuser", "id": 1, 'role': 'admin'}
  

@pytest.mark.asyncio
async def test_get_current_user_missing_payload():
    encode = { "role": "user"}
    token = jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)

    with pytest.raises(Exception) as exc_info:
        await get_current_user(token=token)

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Could not validate credentials"