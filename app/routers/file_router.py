import hashlib
import os
from typing import Optional

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.magic import lm
from app.database import get_db
from app.models.file_model import File as FileModel
from app.utils.read_file import read_pdf_file

router = APIRouter(tags=["files"])


def generate_file_hash(file_content: bytes) -> str:
    """
    Generate MD5 hash of file contents
    """
    return hashlib.md5(file_content).hexdigest()


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    user_id: int = Form(...),
    folder_id: int = Form(...),
    db: Session = Depends(get_db),
):
    """
    Upload a file and store its metadata in the database

    - Generates a unique filename
    - Stores file locally
    - Saves file metadata to database
    """
    try:
        # Read file content
        file_content = await file.read()

        # Generate hash
        file_hash = generate_file_hash(file_content)

        # Create local storage directory if it doesn't exist
        storage_dir = os.path.join(os.getcwd(), "uploaded_files")
        os.makedirs(storage_dir, exist_ok=True)

        # Generate unique filename
        stored_filename = f"{file_hash}_{file.filename}"
        stored_path = os.path.join(storage_dir, stored_filename)

        # Save file
        with open(stored_path, "wb") as buffer:
            buffer.write(file_content)

        # Read PDF contents
        file_contents = read_pdf_file(stored_path)

        summary = await lm.summarize_text(text="\n".join(file_contents))
        print(summary)
        # Create database entry
        db_file = FileModel(
            user_id=user_id,
            folder_id=folder_id,
            file_name=file.filename,
            file_path=file.filename,
            file_summary=summary,
            file_hash=file_hash,
            stored_path=stored_path,
        )

        # Add to database
        db.add(db_file)
        db.commit()
        db.refresh(db_file)

        return {
            "message": "File uploaded successfully",
            "file_id": db_file.id,
            "file_hash": file_hash,
        }

    except Exception as e:
        # Log the full exception for debugging
        print(f"File upload error: {type(e).__name__} - {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("")
async def list_files(
    user_id: int = 1, db: Session = Depends(get_db)  # Default to user 1 for now
):
    """
    List all files for a given user
    """
    files = db.query(FileModel).filter(FileModel.user_id == user_id).all()
    return [
        {
            "id": file.id,
            "folder_id": file.folder_id,
            "file_name": file.file_name,
            "file_hash": file.file_hash,
            "file_summary": file.file_summary,
            "directory": await lm.organize_file(
                file.file_name,
                file.file_summary,
                ["AI research papers", "Misc", "Trash"],
            ),
        }
        for file in files
    ]
