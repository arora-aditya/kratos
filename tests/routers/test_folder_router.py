import os
import uuid

from app.models.folder_model import Folder
from tests.conftest import create_test_user


def test_create_folder(client, db):
    """
    Test folder creation functionality
    """
    # Create a test user
    user_id = create_test_user(client)

    # Prepare folder details
    folder_name = f"test_folder_{uuid.uuid4().hex[:8]}"
    folder_path = f"/test/path/{folder_name}"

    # Create folder
    response = client.post(
        "/folders/",
        json={
            "folder_name": folder_name,
            "folder_path": folder_path,
            "user_id": user_id,
        },
    )

    # Assert response
    assert response.status_code == 200
    response_data = response.json()
    assert "folder_id" in response_data
    assert response_data["folder_path"] == folder_path

    # Verify folder was saved in database
    folder_record = db.query(Folder).filter_by(id=response_data["folder_id"]).first()
    assert folder_record is not None
    assert folder_record.folder_name == folder_name
    assert folder_record.folder_path == folder_path
    assert folder_record.user_id == user_id


def test_list_folders(client, db):
    """
    Test listing folders for a user
    """
    # Create a test user
    user_id = create_test_user(client)

    # Create some test folders
    test_folders = [
        Folder(
            user_id=user_id,
            folder_name=f"test_folder_{i}",
            folder_path=f"/test/path/folder_{i}",
        )
        for i in range(3)
    ]

    # Add folders to database
    db.add_all(test_folders)
    db.commit()

    # Make request to list folders
    response = client.get(f"/folders?user_id={user_id}")

    # Assert response
    assert response.status_code == 200
    folders = response.json()

    # Check that all test folders are returned
    assert len(folders) == 3
    returned_folder_names = {folder["folder_name"] for folder in folders}
    expected_folder_names = {f"test_folder_{i}" for i in range(3)}
    assert returned_folder_names == expected_folder_names


def test_create_folder_no_user_id(client):
    """
    Test folder creation without user ID
    """
    # Attempt folder creation without user ID
    response = client.post(
        "/folders/",
        json={
            "folder_name": "test_folder",
            "folder_path": "/test/path",
        },
    )

    # Assert error response
    assert response.status_code == 422  # Unprocessable Entity


def test_link_files_to_folder(client, db):
    """
    Test linking files to a folder
    """

    # Create a test user
    user_id = create_test_user(client)

    # Create a test folder
    folder_response = client.post(
        "/folders/",
        json={
            "folder_name": "test_folder",
            "folder_path": "/test/path",
            "user_id": user_id,
        },
    )
    folder_id = folder_response.json()["folder_id"]

    # Use the PDF file from test data
    pdf_path = os.path.join(os.path.dirname(__file__), "data", "2504.07936.pdf")

    # Create some test files to link
    file_responses = []
    for i in range(3):
        with open(pdf_path, "rb") as file:
            file_response = client.post(
                "/files/upload",
                files={"file": file},
                data={"user_id": str(user_id), "folder_id": "1"},
            )
        assert file_response.status_code == 200
        file_responses.append(int(file_response.json()["file_id"]))

    # Link files to the folder
    link_response = client.post(
        f"/folders/{folder_id}/link_files",
        json=file_responses,
    )

    print(link_response.json())
    # Assert response
    assert link_response.status_code == 200
    assert link_response.json()["folder_id"] == folder_id
    assert set(link_response.json()["linked_file_ids"]) == set(file_responses)


def test_delete_folder(client, db):
    """
    Test deleting a folder
    """
    # Create a test user
    user_id = create_test_user(client)

    # Create a test folder
    folder_response = client.post(
        "/folders/",
        json={
            "folder_name": "test_folder",
            "folder_path": "/test/path",
            "user_id": user_id,
        },
    )
    folder_id = folder_response.json()["folder_id"]

    # Delete the folder
    delete_response = client.delete(f"/folders/{folder_id}")

    # Assert response
    assert delete_response.status_code == 200
    assert delete_response.json()["folder_id"] == folder_id

    # Verify folder was deleted from database
    folder_record = db.query(Folder).filter_by(id=folder_id).first()
    assert folder_record is None


def test_delete_non_empty_folder(client, db):
    """
    Test deleting a folder with files
    """

    # Create a test user
    user_id = create_test_user(client)

    # Create a test folder
    folder_response = client.post(
        "/folders/",
        json={
            "folder_name": "test_folder",
            "folder_path": "/test/path",
            "user_id": user_id,
        },
    )
    folder_id = folder_response.json()["folder_id"]

    # Use the PDF file from test data
    pdf_path = os.path.join(os.path.dirname(__file__), "data", "2504.07936.pdf")

    # Create a test file and link it to the folder
    with open(pdf_path, "rb") as file:
        file_response = client.post(
            "/files/upload",
            files={"file": file},
            data={"user_id": str(user_id), "folder_id": str(folder_id)},
        )
        file_id = file_response.json()["file_id"]

    # Attempt to delete the folder
    delete_response = client.delete(f"/folders/{folder_id}")

    # Assert error response
    assert delete_response.status_code == 400
    assert "Folder is not empty" in delete_response.json()["detail"]


def test_link_files_to_nonexistent_folder_returns_404(client):
    """
    Test linking files to a folder that does not exist returns 404 (not 500)
    """
    response = client.post("/folders/99999/link_files", json=[1, 2])
    assert response.status_code == 404
    assert response.json()["detail"] == "Folder not found"
