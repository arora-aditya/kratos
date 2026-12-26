import os
import tempfile

from app.models.file_model import File as FileModel


def test_upload_file(client, db):
    """
    Test file upload functionality
    """

    # Use the actual PDF file
    pdf_path = os.path.join(os.path.dirname(__file__), "data", "2504.07936.pdf")

    # Prepare file for upload
    with open(pdf_path, "rb") as file:
        response = client.post(
            "/files/upload",
            files={"file": file},
            data={"user_id": "1", "folder_id": "1"},
        )

    # Assert response
    assert response.status_code == 200
    response_data = response.json()
    assert "file_id" in response_data
    assert "file_hash" in response_data

    # Verify file was saved in database
    file_record = db.query(FileModel).filter_by(id=response_data["file_id"]).first()
    assert file_record is not None
    assert file_record.file_name == "2504.07936.pdf"
    assert file_record.stored_path is not None

    # Verify file was saved on disk
    assert os.path.exists(file_record.stored_path)

    # Verify file summary was generated with mock
    assert (
        file_record.file_summary == "Mocked summary of the document"
    ), "File summary should match mock"


def test_list_files(client, db):
    """
    Test listing files for a user
    """
    # Create some test files
    test_files = [
        FileModel(
            user_id=1,
            folder_id=1,
            file_name=f"test_file_{i}.txt",
            file_path=f"test_path_{i}",
            file_hash=f"hash_{i}",
            stored_path=f"/tmp/test_file_{i}.txt",
        )
        for i in range(3)
    ]

    # Add files to database
    db.add_all(test_files)
    db.commit()

    # Make request to list files
    response = client.get("/files?user_id=1")

    # Assert response
    assert response.status_code == 200
    files = response.json()

    # Check that all test files are returned
    assert len(files) == 3
    returned_file_names = {file["file_name"] for file in files}
    expected_file_names = {f"test_file_{i}.txt" for i in range(3)}
    assert returned_file_names == expected_file_names


def test_upload_file_no_user_id(client):
    """
    Test file upload without user ID
    """
    pdf_path = os.path.join(os.path.dirname(__file__), "data", "2504.07936.pdf")

    # Attempt upload without user ID
    with open(pdf_path, "rb") as file:
        response = client.post(
            "/files/upload", files={"file": file}, data={"folder_id": "1"}
        )

    # Assert error response
    assert response.status_code == 422  # Unprocessable Entity


def test_upload_file_no_folder_id(client):
    """
    Test file upload without folder ID
    """
    pdf_path = os.path.join(os.path.dirname(__file__), "data", "2504.07936.pdf")

    # Attempt upload without folder ID
    with open(pdf_path, "rb") as file:
        response = client.post(
            "/files/upload", files={"file": file}, data={"user_id": "1"}
        )

    # Assert error response
    assert response.status_code == 422  # Unprocessable Entity


def test_upload_empty_file(client, db):
    """
    Test uploading an empty file
    """

    with tempfile.NamedTemporaryFile(
        delete=False, mode="wb", suffix=".pdf"
    ) as temp_file:
        temp_file.close()  # Create an empty file

        # Attempt upload of empty file
        with open(temp_file.name, "rb") as file:
            response = client.post(
                "/files/upload",
                files={"file": file},
                data={"user_id": "1", "folder_id": "1"},
            )

    # Clean up the temporary file
    os.unlink(temp_file.name)

    # Assert successful upload (empty files are valid)
    assert response.status_code == 200
    response_data = response.json()
    assert "file_id" in response_data
    assert "file_hash" in response_data

    # Clean up stored upload artifact
    file_record = db.query(FileModel).filter_by(id=response_data["file_id"]).first()
    if file_record and file_record.stored_path and os.path.exists(file_record.stored_path):
        os.remove(file_record.stored_path)


def test_upload_sanitizes_filename_and_rejects_dot_names(client, db):
    """
    Test that path traversal segments are stripped and invalid dot names are rejected
    """
    # Traversal filename is sanitized to basename
    response = client.post(
        "/files/upload",
        files={"file": ("../../escaped.txt", b"hello world", "text/plain")},
        data={"user_id": "1", "folder_id": "1"},
    )
    assert response.status_code == 200
    file_id = response.json()["file_id"]
    record = db.query(FileModel).filter_by(id=file_id).first()
    assert record is not None
    assert record.file_name == "escaped.txt"
    assert record.file_path == "escaped.txt"
    storage_dir = os.path.realpath(os.path.join(os.getcwd(), "uploaded_files"))
    assert os.path.commonpath([storage_dir, os.path.realpath(record.stored_path)]) == storage_dir
    if os.path.exists(record.stored_path):
        os.remove(record.stored_path)

    # Dot filenames are rejected
    for bad_name in ["..", ".", "/"]:
        bad_response = client.post(
            "/files/upload",
            files={"file": (bad_name, b"data", "text/plain")},
            data={"user_id": "1", "folder_id": "1"},
        )
        assert bad_response.status_code == 400


def test_upload_content_update_removes_old_stored_file(client, db):
    """
    Test that re-uploading a file with updated content cleans up the previous stored file
    """
    first_resp = client.post(
        "/files/upload",
        files={"file": ("notes.txt", b"version 1", "text/plain")},
        data={"user_id": "1", "folder_id": "1"},
    )
    assert first_resp.status_code == 200
    file_id = first_resp.json()["file_id"]
    first_record = db.query(FileModel).filter_by(id=file_id).first()
    old_path = first_record.stored_path
    assert os.path.exists(old_path)

    second_resp = client.post(
        "/files/upload",
        files={"file": ("notes.txt", b"version 2 updated", "text/plain")},
        data={"user_id": "1", "folder_id": "1"},
    )
    assert second_resp.status_code == 200
    assert second_resp.json()["action"] == "content_updated"

    db.expire_all()
    updated_record = db.query(FileModel).filter_by(id=file_id).first()
    new_path = updated_record.stored_path
    assert new_path != old_path
    assert os.path.exists(new_path)
    assert not os.path.exists(old_path)

    # Cleanup
    os.remove(new_path)
