import os
import tempfile
import pytest

from app.models.file_model import File as FileModel

def test_upload_file(client, db):
    """
    Test file upload functionality
    """
    # Create a temporary file for upload
    with tempfile.NamedTemporaryFile(delete=False, mode='w+', suffix='.txt') as temp_file:
        temp_file.write("Test file content")
        temp_file.flush()
        temp_file.seek(0)
        
        # Prepare file for upload
        with open(temp_file.name, 'rb') as file:
            response = client.post(
                "/files/upload",
                files={"file": file},
                data={
                    "user_id": "1",
                    "summary": "Test file upload"
                }
            )
    
    # Clean up the temporary file
    os.unlink(temp_file.name)
    
    # Assert response
    assert response.status_code == 200
    response_data = response.json()
    assert "file_id" in response_data
    assert "file_hash" in response_data
    
    # Verify file was saved in database
    file_record = db.query(FileModel).filter_by(id=response_data["file_id"]).first()
    assert file_record is not None
    assert file_record.file_name is not None
    assert file_record.stored_path is not None
    
    # Verify file was saved on disk
    assert os.path.exists(file_record.stored_path)

def test_list_files(client, db):
    """
    Test listing files for a user
    """
    # Create some test files
    test_files = [
        FileModel(
            user_id=1, 
            file_name=f"test_file_{i}.txt", 
            file_path=f"test_path_{i}", 
            file_hash=f"hash_{i}", 
            stored_path=f"/tmp/test_file_{i}.txt"
        ) for i in range(3)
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
    returned_file_names = {file['file_name'] for file in files}
    expected_file_names = {f"test_file_{i}.txt" for i in range(3)}
    assert returned_file_names == expected_file_names

def test_upload_file_no_user_id(client):
    """
    Test file upload without user ID
    """
    with tempfile.NamedTemporaryFile(delete=False, mode='w+', suffix='.txt') as temp_file:
        temp_file.write("Test file content")
        temp_file.flush()
        temp_file.seek(0)
        
        # Attempt upload without user ID
        with open(temp_file.name, 'rb') as file:
            response = client.post(
                "/files/upload",
                files={"file": file}
            )
    
    # Clean up the temporary file
    os.unlink(temp_file.name)
    
    # Assert error response
    assert response.status_code == 422  # Unprocessable Entity

def test_upload_empty_file(client):
    """
    Test uploading an empty file
    """
    with tempfile.NamedTemporaryFile(delete=False, mode='w+', suffix='.txt') as temp_file:
        temp_file.close()  # Create an empty file
        
        # Attempt upload of empty file
        with open(temp_file.name, 'rb') as file:
            response = client.post(
                "/files/upload",
                files={"file": file},
                data={
                    "user_id": "1",
                    "summary": "Empty file test"
                }
            )
    
    # Clean up the temporary file
    os.unlink(temp_file.name)
    
    # Assert successful upload (empty files are valid)
    assert response.status_code == 200
    response_data = response.json()
    assert "file_id" in response_data
    assert "file_hash" in response_data
