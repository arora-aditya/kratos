import uuid
import warnings

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.ai.magic import lm
from app.database import Base, get_db
from app.main import app

# Track created database engines to ensure cleanup
_test_database_engines = []


def create_test_engine():
    """
    Create a fresh in-memory SQLite database engine with a unique name
    """
    test_database_url = f"sqlite:///:memory:{uuid.uuid4().hex}"

    engine = create_engine(test_database_url, connect_args={"check_same_thread": False})
    _test_database_engines.append(engine)
    return engine


def create_test_session_local(engine):
    """
    Create a session local for the given engine
    """
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def cleanup_test_databases():
    """
    Cleanup all created test database engines
    """
    global _test_database_engines
    for engine in _test_database_engines:
        try:
            engine.dispose()
        except Exception:
            pass
    _test_database_engines.clear()


@pytest.fixture(scope="function")
def mock_summarize(monkeypatch):
    """Monkeypatch the summarize_text method to return a mock summary for all tests"""

    async def mock_summarize_text(text):
        return "Mocked summary of the document"

    monkeypatch.setattr(lm, "summarize_text", mock_summarize_text)
    return mock_summarize_text


@pytest.fixture(scope="function")
def db():
    """
    Create a new database session for each test function
    """
    # Import models to ensure they are registered
    from app.models import file_model, user_model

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


def pytest_runtest_teardown(item, nextitem):
    """
    Teardown function to cleanup test databases after each test
    """
    cleanup_test_databases()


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
