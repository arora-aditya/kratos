import os
import tempfile
import hashlib
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
import pytest

from app.main import app
from app.database import get_db
from app.models.user_model import User
from app.models.folder_model import Folder
from app.models.file_model import File


@pytest.fixture
def temp_file():
    """Create a temporary file for testing"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("Test file content for sync testing")
        temp_path = f.name
    
    yield temp_path
    
    # Cleanup
    try:
        os.unlink(temp_path)
    except FileNotFoundError:
        pass


@pytest.fixture  
def temp_pdf_file():
    """Create a temporary PDF file for testing"""
    # Create a simple PDF-like file (not a real PDF, just for testing file handling)
    with tempfile.NamedTemporaryFile(mode='wb', suffix='.pdf', delete=False) as f:
        # Write some binary data that looks like a PDF header
        f.write(b'%PDF-1.4\n%Test PDF content for sync testing')
        temp_path = f.name
    
    yield temp_path
    
    # Cleanup
    try:
        os.unlink(temp_path)
    except FileNotFoundError:
        pass


class TestFileSync:
    def test_check_file_by_hash_not_exists(self, client: TestClient, db: Session):
        """Test checking for a file hash that doesn't exist"""
        response = client.get("/files/check-hash/nonexistent_hash")
        
        assert response.status_code == 200
        data = response.json()
        assert data["exists"] is False

    def test_check_file_by_hash_exists(self, client: TestClient, db: Session, test_user: User, test_folder: Folder):
        """Test checking for a file hash that exists"""
        # Create a test file
        file_hash = "test_hash_123"
        # Store IDs to avoid session issues
        user_id = test_user.id
        folder_id = test_folder.id
        
        test_file = File(
            user_id=user_id,
            folder_id=folder_id,
            file_name="test.txt",
            file_path="/test/path/test.txt",
            file_summary="Test file",
            file_hash=file_hash,
            stored_path="/stored/path/test.txt"
        )
        db.add(test_file)
        db.commit()
        db.refresh(test_file)
        
        response = client.get(f"/files/check-hash/{file_hash}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["exists"] is True
        assert data["file_id"] == test_file.id
        assert data["file_name"] == "test.txt"
        assert data["file_path"] == "/test/path/test.txt"
        assert data["folder_id"] == folder_id

    def test_sync_file_new(self, client: TestClient, db: Session, test_user: User, test_folder: Folder, temp_file):
        """Test syncing a new file"""
        # Read the temp file to get its hash
        with open(temp_file, 'rb') as f:
            content = f.read()
        file_hash = hashlib.md5(content).hexdigest()
        
        # Store IDs to avoid session issues
        user_id = test_user.id
        folder_id = test_folder.id
        
        sync_data = {
            "file_path": temp_file,
            "file_name": os.path.basename(temp_file),
            "file_hash": file_hash,
            "folder_id": folder_id,
            "user_id": user_id,
            "file_size": len(content),
            "last_modified": "2024-01-01T00:00:00"
        }
        
        response = client.post("/files/sync", json=sync_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["action"] == "created"
        assert "file_id" in data
        
        # Verify file was created in database
        created_file = db.query(File).filter(File.id == data["file_id"]).first()
        assert created_file is not None
        assert created_file.file_hash == file_hash
        assert created_file.folder_id == folder_id

    def test_sync_file_existing_same_location(self, client: TestClient, db: Session, test_user: User, test_folder: Folder, temp_file):
        """Test syncing a file that already exists in the same location"""
        # Read the temp file to get its hash
        with open(temp_file, 'rb') as f:
            content = f.read()
        file_hash = hashlib.md5(content).hexdigest()
        
        # Create the file first
        existing_file = File(
            user_id=test_user.id,
            folder_id=test_folder.id,
            file_name=os.path.basename(temp_file),
            file_path=temp_file,
            file_summary="",
            file_hash=file_hash,
            stored_path=temp_file
        )
        db.add(existing_file)
        db.commit()
        db.refresh(existing_file)
        
        sync_data = {
            "file_path": temp_file,
            "file_name": os.path.basename(temp_file),
            "file_hash": file_hash,
            "folder_id": test_folder.id,
            "user_id": test_user.id
        }
        
        response = client.post("/files/sync", json=sync_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["action"] == "exists"
        assert data["file_id"] == existing_file.id

    def test_sync_file_existing_different_location(self, client: TestClient, db: Session, test_user: User, test_folder: Folder, temp_file):
        """Test syncing a file that exists but in a different location"""
        # Read the temp file to get its hash
        with open(temp_file, 'rb') as f:
            content = f.read()
        file_hash = hashlib.md5(content).hexdigest()
        
        # Store IDs to avoid session issues
        user_id = test_user.id
        folder_id = test_folder.id
        
        # Create another folder
        other_folder = Folder(
            user_id=user_id,
            folder_name="other_folder",
            folder_path="/other/path"
        )
        db.add(other_folder)
        db.commit()
        db.refresh(other_folder)
        other_folder_id = other_folder.id
        
        # Create the file in the other folder first
        existing_file = File(
            user_id=user_id,
            folder_id=other_folder_id,
            file_name=os.path.basename(temp_file),
            file_path="/old/path/" + os.path.basename(temp_file),
            file_summary="",
            file_hash=file_hash,
            stored_path=temp_file
        )
        db.add(existing_file)
        db.commit()
        db.refresh(existing_file)
        existing_file_id = existing_file.id
        
        sync_data = {
            "file_path": temp_file,
            "file_name": os.path.basename(temp_file),
            "file_hash": file_hash,
            "folder_id": folder_id,
            "user_id": user_id
        }
        
        response = client.post("/files/sync", json=sync_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["action"] == "updated"
        assert data["file_id"] == existing_file_id
        
        # Verify the file was updated by querying fresh from database
        updated_file = db.query(File).filter(File.id == existing_file_id).first()
        assert updated_file.folder_id == folder_id
        assert updated_file.file_path == temp_file

    def test_sync_file_nonexistent(self, client: TestClient, db: Session, test_user: User, test_folder: Folder):
        """Test syncing a file that doesn't exist on disk"""
        # Store IDs to avoid session issues
        user_id = test_user.id
        folder_id = test_folder.id
        
        sync_data = {
            "file_path": "/nonexistent/file.txt",
            "file_name": "file.txt", 
            "file_hash": "fake_hash",
            "folder_id": folder_id,
            "user_id": user_id
        }
        
        response = client.post("/files/sync", json=sync_data)
        
        assert response.status_code == 404
        assert "File not found on disk" in response.json()["detail"]

    def test_sync_file_hash_mismatch(self, client: TestClient, db: Session, test_user: User, test_folder: Folder, temp_file):
        """Test syncing a file with incorrect hash"""
        # Store IDs to avoid session issues
        user_id = test_user.id
        folder_id = test_folder.id
        
        sync_data = {
            "file_path": temp_file,
            "file_name": os.path.basename(temp_file),
            "file_hash": "wrong_hash",
            "folder_id": folder_id,
            "user_id": user_id
        }
        
        response = client.post("/files/sync", json=sync_data)
        
        assert response.status_code == 400
        assert "File hash mismatch" in response.json()["detail"]

    def test_bulk_sync_files_mixed_results(self, client: TestClient, db: Session, test_user: User, test_folder: Folder, temp_file):
        """Test bulk syncing files with mixed results"""
        # Read the temp file to get its hash
        with open(temp_file, 'rb') as f:
            content = f.read()
        file_hash = hashlib.md5(content).hexdigest()
        
        # Store IDs to avoid session issues
        user_id = test_user.id
        folder_id = test_folder.id
        
        # Create one existing file
        existing_file = File(
            user_id=user_id,
            folder_id=folder_id,
            file_name="existing.txt",
            file_path="/existing/path.txt",
            file_summary="",
            file_hash="existing_hash",
            stored_path="/stored/existing.txt"
        )
        db.add(existing_file)
        db.commit()
        
        bulk_sync_data = {
            "files": [
                {
                    "file_path": temp_file,
                    "file_name": os.path.basename(temp_file),
                    "file_hash": file_hash,
                    "folder_id": folder_id,
                    "user_id": user_id
                },
                {
                    "file_path": "/nonexistent/file.txt",
                    "file_name": "nonexistent.txt",
                    "file_hash": "fake_hash",
                    "folder_id": folder_id,
                    "user_id": user_id
                },
                {
                    "file_path": "/existing/path.txt",
                    "file_name": "existing.txt",
                    "file_hash": "existing_hash",
                    "folder_id": folder_id,
                    "user_id": user_id
                }
            ],
            "user_id": user_id
        }
        
        response = client.post("/files/bulk-sync", json=bulk_sync_data)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check summary
        summary = data["summary"]
        assert summary["created"] == 1  # temp_file should be created
        assert summary["errors"] >= 1   # nonexistent file should error
        assert summary["existing"] == 1 # existing file should be detected
        assert summary["total"] == 3
        
        # Check individual results
        results = data["results"]
        assert len(results) == 3
        
        # Find results by file path
        temp_result = next(r for r in results if r["file_path"] == temp_file)
        assert temp_result["action"] == "created"
        assert temp_result["status"] == "success"
        
        nonexistent_result = next(r for r in results if r["file_path"] == "/nonexistent/file.txt")
        assert nonexistent_result["action"] == "error"
        assert nonexistent_result["status"] == "error"

    def test_bulk_sync_files_empty_list(self, client: TestClient, db: Session, test_user: User):
        """Test bulk syncing with empty file list"""
        # Store ID to avoid session issues
        user_id = test_user.id
        
        bulk_sync_data = {
            "files": [],
            "user_id": user_id
        }
        
        response = client.post("/files/bulk-sync", json=bulk_sync_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["summary"]["total"] == 0
        assert data["summary"]["created"] == 0
        assert data["summary"]["errors"] == 0
        assert len(data["results"]) == 0