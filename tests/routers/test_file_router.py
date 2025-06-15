import os
import tempfile

from app.ai.magic import lm
from app.models.file_model import File as FileModel


def test_upload_file(client, db, monkeypatch):
    """
    Test file upload functionality
    """

    # Mock the summarize_text method
    async def mock_summarize_text(text):
        return "Mocked summary of the document"

    monkeypatch.setattr(lm, "summarize_text", mock_summarize_text)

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


def test_list_files(client, db, monkeypatch):
    """
    Test listing files for a user
    """
    # Mock the organize_file method
    async def mock_organize_file(file_name, file_summary, directories):
        return "Misc"
    
    monkeypatch.setattr(lm, "organize_file", mock_organize_file)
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


def test_upload_empty_file(client, monkeypatch):
    """
    Test uploading an empty file
    """

    # Mock the summarize_text method
    async def mock_summarize_text(text):
        return "Mocked summary of the document"

    monkeypatch.setattr(lm, "summarize_text", mock_summarize_text)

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
