import os
import uuid
import warnings

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.ai.magic import lm
from app.database import Base, get_db
from app.main import app
from app.models.user_model import User
from app.models.folder_model import Folder

DATABASE_NAME = "test_database.db"


def create_test_engine():
    """
    Create a fresh in-memory SQLite database engine with a unique name
    """
    test_database_url = f"sqlite:///{DATABASE_NAME}"

    engine = create_engine(test_database_url, connect_args={"check_same_thread": False})
    return engine


def create_test_session_local(engine):
    """
    Create a session local for the given engine
    """
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function", autouse=True)
def mock_ai_services(monkeypatch):
    """Automatically monkeypatch all AI service methods for all tests to prevent real API calls"""

    async def mock_summarize_text(text):
        _ = text  # Acknowledge unused parameter
        return "Mocked summary of the document"

    async def mock_organize_file(file_name, text, directories):
        _ = file_name, text  # Acknowledge unused parameters
        # Return the first directory if available, otherwise "Misc"
        return directories[0] if directories else "Misc"

    # Monkeypatch both AI service methods
    monkeypatch.setattr(lm, "summarize_text", mock_summarize_text)
    monkeypatch.setattr(lm, "organize_file", mock_organize_file)
    
    return {
        "summarize_text": mock_summarize_text,
        "organize_file": mock_organize_file
    }


@pytest.fixture(scope="function")
def mock_summarize(monkeypatch):
    """Monkeypatch the summarize_text method to return a mock summary for all tests"""

    async def mock_summarize_text(text):
        _ = text  # Acknowledge unused parameter
        return "Mocked summary of the document"

    monkeypatch.setattr(lm, "summarize_text", mock_summarize_text)
    return mock_summarize_text


@pytest.fixture(scope="function")
def db():
    """
    Create a new database session for each test function
    """
    # Create a fresh engine for this test
    test_engine = create_test_engine()
    TestingSessionLocal = create_test_session_local(test_engine)

    # Create all tables
    Base.metadata.create_all(bind=test_engine)

    # Create a new database session
    session = TestingSessionLocal()

    try:
        yield session
    finally:
        # Rollback any pending transactions and close the session
        session.rollback()
        session.close()
        os.remove(DATABASE_NAME)


@pytest.fixture(scope="function")
def client(db):
    # Suppress the httpx deprecation warning
    warnings.filterwarnings("ignore", category=DeprecationWarning, module="httpx")

    def override_get_db():
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_user(db):
    """Create a test user for testing"""
    user = User(username="test_user")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture(scope="function")
def test_folder(db, test_user, tmp_path):
    """Create a test folder backed by a temporary directory for testing"""
    folder = Folder(
        user_id=test_user.id,
        folder_name="test_folder",
        folder_path=str(tmp_path),
    )
    db.add(folder)
    db.commit()
    db.refresh(folder)
    return folder


def create_test_folder(client, user_id):
    """
    Create a test folder and return its folder ID

    :param client: TestClient instance
    :return: folder ID of the created folder
    """
    # Generate a unique folder name
    folder_name = f"test_folder_{uuid.uuid4().hex[:8]}"
    folder_path = f"test_folder_{uuid.uuid4().hex[:8]}"

    folder_response = client.post(
        "/folders/",
        json={
            "folder_name": folder_name,
            "folder_path": folder_path,
            "user_id": user_id,
        },
    )
    print(folder_response.json())
    return int(folder_response.json()["id"])


def create_test_user(client):
    """
    Create a test user and return their user ID

    :param client: TestClient instance
    :return: user ID of the created user
    """
    # Generate a unique username
    username = f"test_user_{uuid.uuid4().hex[:8]}"

    user_response = client.post("/users/", json={"username": username})
    print(user_response.json())
    assert user_response.status_code == 200
    return int(user_response.json()["id"])
