import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.models.user_model import User
from app.routers.user_router import UserCreateData, create_user


def test_create_user(db: Session):
    """
    Test creating a new user
    """
    # Create a user
    username = "testuser"
    user = create_user(UserCreateData(username=username), db)

    # Check user was created correctly
    assert user.username == username

    # Verify user exists in database
    existing_user = db.query(User).filter(User.username == username).first()
    assert existing_user is not None
    assert existing_user.username == username


def test_create_duplicate_user(db: Session):
    """
    Test that creating a user with an existing username fails
    """
    # Create first user
    username = "duplicateuser"
    create_user(UserCreateData(username=username), db)

    with pytest.raises(HTTPException) as exc_info:
        create_user(UserCreateData(username=username), db)

    # Check the exception details
    assert exc_info.value.status_code == 400
    assert "Username already exists" in str(exc_info.value.detail)


def test_create_user_endpoint(client, db: Session):
    """
    Test the user creation endpoint
    """
    # Send a POST request to create a user
    response = client.post(
        "/users/",
        json={
            "username": "integrationuser",
        },
    )

    print(response.json())
    assert response.status_code == 200
    user_data = response.json()
    assert user_data["username"] == "integrationuser"


def test_create_duplicate_user_endpoint(client, db: Session):
    """
    Test the user creation endpoint with a duplicate username
    """
    # Create first user
    client.post(
        "/users/",
        json={
            "username": "duplicateendpointuser",
        },
    )

    # Try to create same user again
    response = client.post(
        "/users/",
        json={
            "username": "duplicateendpointuser",
        },
    )

    # Check response
    assert response.status_code == 400
    assert "Username already exists" in response.json()["detail"]
