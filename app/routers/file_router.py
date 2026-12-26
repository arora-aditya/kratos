import hashlib
import os
from typing import List, Optional

from app.ai.magic import lm
from app.database import get_db
from app.models.file_model import File as FileModel
from app.models.folder_model import Folder as FolderModel
from app.utils.read_file import read_pdf_file
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

router = APIRouter(tags=["files"])


def sanitize_filename(filename: Optional[str]) -> str:
    """
    Sanitize an uploaded filename to prevent path traversal and invalid names.
    """
    if not filename or "\x00" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    sanitized = os.path.basename(filename.replace("\\", "/")).strip()
    if not sanitized or sanitized in {".", ".."}:
        raise HTTPException(status_code=400, detail="Invalid filename")
    return sanitized


def validate_path_in_registered_folders(
    file_path: str, user_id: int, db: Session
) -> str:
    """
    Validate that the resolved file_path is strictly contained within one of
    the user's registered Folder.folder_path directories.
    """
    if not file_path or "\x00" in file_path:
        raise HTTPException(status_code=400, detail="Invalid file path")

    folders = db.query(FolderModel).filter(FolderModel.user_id == user_id).all()
    if not folders:
        raise HTTPException(
            status_code=403, detail="File path is outside registered folders"
        )

    real_file = os.path.realpath(file_path)
    for folder in folders:
        if not folder.folder_path:
            continue
        real_folder = os.path.realpath(folder.folder_path)
        try:
            if (
                os.path.commonpath([real_folder, real_file]) == real_folder
                and real_file != real_folder
            ):
                return real_file
        except ValueError:
            continue

    raise HTTPException(
        status_code=403, detail="File path is outside registered folders"
    )


class FileSyncRequest(BaseModel):
    file_path: str
    file_name: str
    file_hash: str
    folder_id: int
    user_id: int
    file_size: Optional[int] = None
    last_modified: Optional[str] = None


class BulkFileSyncRequest(BaseModel):
    files: List[FileSyncRequest]
    user_id: int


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
        safe_filename = sanitize_filename(file.filename)

        # Read file content
        file_content = await file.read()

        # Generate hash
        file_hash = generate_file_hash(file_content)

        # Check if a file with the same name already exists in this folder
        existing_file = (
            db.query(FileModel)
            .filter(
                FileModel.file_path == safe_filename,
                FileModel.folder_id == folder_id,
                FileModel.user_id == user_id,
            )
            .first()
        )

        # Create local storage directory if it doesn't exist
        storage_dir = os.path.realpath(os.path.join(os.getcwd(), "uploaded_files"))
        os.makedirs(storage_dir, exist_ok=True)

        # Generate unique filename
        stored_filename = f"{file_hash}_{safe_filename}"
        stored_path = os.path.realpath(os.path.join(storage_dir, stored_filename))
        if (
            os.path.commonpath([storage_dir, stored_path]) != storage_dir
            or stored_path == storage_dir
        ):
            raise HTTPException(status_code=400, detail="Invalid filename")

        # Save file
        with open(stored_path, "wb") as buffer:
            buffer.write(file_content)

        # Generate summary for PDF files, empty for others
        summary = ""
        if safe_filename.lower().endswith(".pdf"):
            try:
                file_contents = read_pdf_file(stored_path)
                summary = await lm.summarize_text(text="\n".join(file_contents))
                print(summary)
            except Exception as e:
                print(f"Failed to process PDF: {e}")
                summary = "Failed to process PDF content"
        else:
            summary = ""

        if existing_file:
            # File exists at this path, check if content changed
            if existing_file.file_hash != file_hash:
                # Content changed - update the existing record
                old_stored_path = existing_file.stored_path
                existing_file.file_hash = file_hash
                existing_file.file_name = safe_filename
                existing_file.file_summary = summary
                existing_file.stored_path = stored_path

                # Clean up old physical file if it's different
                if (
                    old_stored_path
                    and old_stored_path != stored_path
                    and os.path.exists(old_stored_path)
                ):
                    try:
                        os.remove(old_stored_path)
                    except OSError as e:
                        print(f"Failed to remove old file: {e}")

                db.commit()
                return {
                    "message": "File content updated",
                    "file_id": existing_file.id,
                    "file_hash": file_hash,
                    "action": "content_updated",
                }
            else:
                # Same file, same content - remove the newly uploaded duplicate
                try:
                    if existing_file.stored_path != stored_path and os.path.exists(
                        stored_path
                    ):
                        os.remove(stored_path)
                except OSError as e:
                    print(f"Failed to remove duplicate file: {e}")

                return {
                    "message": "File already exists",
                    "file_id": existing_file.id,
                    "file_hash": file_hash,
                    "action": "exists",
                }

        # Create new database entry
        db_file = FileModel(
            user_id=user_id,
            folder_id=folder_id,
            file_name=safe_filename,
            file_path=safe_filename,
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
            "action": "created",
        }

    except HTTPException:
        raise
    except Exception as e:
        # Log the full exception for debugging
        print(f"File upload error: {type(e).__name__} - {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to upload file")


@router.get("/check-hash/{file_hash}")
async def check_file_by_hash(
    file_hash: str, user_id: int = 1, db: Session = Depends(get_db)
):
    """
    Check if a file with the given hash already exists for the user
    """
    existing_file = (
        db.query(FileModel)
        .filter(FileModel.file_hash == file_hash, FileModel.user_id == user_id)
        .first()
    )

    if existing_file:
        return {
            "exists": True,
            "file_id": existing_file.id,
            "file_name": existing_file.file_name,
            "file_path": existing_file.file_path,
            "folder_id": existing_file.folder_id,
        }
    else:
        return {"exists": False}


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
                ["AI research papers", "Misc", "Trash", "Passport documents"],
            ),
        }
        for file in files
    ]


@router.post("/sync")
async def sync_file(
    sync_request: FileSyncRequest,
    db: Session = Depends(get_db),
):
    """
    Sync a single file from the file system.
    Handles new files, moved files, and content updates properly.
    """
    try:
        real_file_path = validate_path_in_registered_folders(
            sync_request.file_path, sync_request.user_id, db
        )

        # First, check if a file already exists at this path and folder
        existing_file_by_path = (
            db.query(FileModel)
            .filter(
                FileModel.file_path == sync_request.file_path,
                FileModel.folder_id == sync_request.folder_id,
                FileModel.user_id == sync_request.user_id,
            )
            .first()
        )

        if existing_file_by_path:
            # File exists at this path, check if content changed
            if existing_file_by_path.file_hash != sync_request.file_hash:
                # Content changed - update the existing record
                existing_file_by_path.file_hash = sync_request.file_hash
                existing_file_by_path.file_name = sync_request.file_name

                # Generate new summary for PDFs
                if sync_request.file_name.lower().endswith(".pdf"):
                    try:
                        if os.path.exists(real_file_path):
                            file_contents = read_pdf_file(real_file_path)
                            existing_file_by_path.file_summary = await lm.summarize_text(text="\n".join(file_contents))
                        else:
                            existing_file_by_path.file_summary = "File not found for summary update"
                    except Exception as e:
                        print(f"Failed to process PDF: {e}")
                        existing_file_by_path.file_summary = "Failed to process PDF content"
                else:
                    existing_file_by_path.file_summary = ""

                db.commit()
                return {
                    "message": "File content updated",
                    "file_id": existing_file_by_path.id,
                    "action": "content_updated",
                }
            else:
                # Same file, same content - no changes needed
                return {
                    "message": "File already exists",
                    "file_id": existing_file_by_path.id,
                    "action": "exists",
                }

        # No file at this path, check if file exists elsewhere (moved file)
        existing_file_by_hash = (
            db.query(FileModel)
            .filter(
                FileModel.file_hash == sync_request.file_hash,
                FileModel.user_id == sync_request.user_id,
            )
            .first()
        )

        if existing_file_by_hash:
            # File exists but at different path - update location
            existing_file_by_hash.file_path = sync_request.file_path
            existing_file_by_hash.folder_id = sync_request.folder_id
            existing_file_by_hash.file_name = sync_request.file_name
            db.commit()
            return {
                "message": "File moved",
                "file_id": existing_file_by_hash.id,
                "action": "updated",
            }

        # File doesn't exist, check if file actually exists on disk
        if not os.path.exists(real_file_path):
            raise HTTPException(status_code=404, detail="File not found on disk")

        # Read file content to verify hash
        with open(real_file_path, "rb") as f:
            file_content = f.read()

        actual_hash = generate_file_hash(file_content)
        if actual_hash != sync_request.file_hash:
            raise HTTPException(
                status_code=400, detail="File hash mismatch - file may have changed"
            )

        # Generate summary for supported file types
        summary = ""
        if sync_request.file_name.lower().endswith(".pdf"):
            try:
                file_contents = read_pdf_file(real_file_path)
                summary = await lm.summarize_text(text="\n".join(file_contents))
            except Exception as e:
                print(f"Failed to process PDF: {e}")
                summary = "Failed to process PDF content"

        # Create new file entry
        db_file = FileModel(
            user_id=sync_request.user_id,
            folder_id=sync_request.folder_id,
            file_name=sync_request.file_name,
            file_path=sync_request.file_path,
            file_summary=summary,
            file_hash=sync_request.file_hash,
            stored_path=sync_request.file_path,  # Using original path for synced files
        )

        db.add(db_file)
        db.commit()
        db.refresh(db_file)

        return {
            "message": "File synced successfully",
            "file_id": db_file.id,
            "action": "created",
        }

    except HTTPException:
        # Re-raise HTTPExceptions as-is (404, 403, 400, etc.)
        raise
    except Exception as e:
        print(f"File sync error: {type(e).__name__} - {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to sync file")


@router.post("/bulk-sync")
async def bulk_sync_files(
    sync_request: BulkFileSyncRequest,
    db: Session = Depends(get_db),
):
    """
    Bulk sync files from the file system.
    Efficiently handles multiple files and avoids duplicates.
    """
    try:
        validated_paths = [
            validate_path_in_registered_folders(
                file_request.file_path, file_request.user_id, db
            )
            for file_request in sync_request.files
        ]

        results = []

        for file_request, real_file_path in zip(sync_request.files, validated_paths):
            try:
                # First, check if a file already exists at this path and folder
                existing_file_by_path = (
                    db.query(FileModel)
                    .filter(
                        FileModel.file_path == file_request.file_path,
                        FileModel.folder_id == file_request.folder_id,
                        FileModel.user_id == file_request.user_id,
                    )
                    .first()
                )

                if existing_file_by_path:
                    # File exists at this path, check if content changed
                    if existing_file_by_path.file_hash != file_request.file_hash:
                        # Content changed - update the existing record
                        existing_file_by_path.file_hash = file_request.file_hash
                        existing_file_by_path.file_name = file_request.file_name

                        # Generate new summary for PDFs
                        if file_request.file_name.lower().endswith(".pdf"):
                            try:
                                if os.path.exists(real_file_path):
                                    file_contents = read_pdf_file(real_file_path)
                                    existing_file_by_path.file_summary = await lm.summarize_text(text="\n".join(file_contents))
                                else:
                                    existing_file_by_path.file_summary = "File not found for summary update"
                            except Exception as e:
                                print(f"Failed to process PDF: {e}")
                                existing_file_by_path.file_summary = "Failed to process PDF content"
                        else:
                            existing_file_by_path.file_summary = ""

                        results.append(
                            {
                                "file_path": file_request.file_path,
                                "file_id": existing_file_by_path.id,
                                "action": "content_updated",
                                "status": "success",
                            }
                        )
                    else:
                        # Same file, same content - no changes needed
                        results.append(
                            {
                                "file_path": file_request.file_path,
                                "file_id": existing_file_by_path.id,
                                "action": "exists",
                                "status": "success",
                            }
                        )
                    continue

                # No file at this path, check if file exists elsewhere (moved file)
                existing_file_by_hash = (
                    db.query(FileModel)
                    .filter(
                        FileModel.file_hash == file_request.file_hash,
                        FileModel.user_id == file_request.user_id,
                    )
                    .first()
                )

                if existing_file_by_hash:
                    # File exists but at different path - update location
                    existing_file_by_hash.file_path = file_request.file_path
                    existing_file_by_hash.folder_id = file_request.folder_id
                    existing_file_by_hash.file_name = file_request.file_name
                    results.append(
                        {
                            "file_path": file_request.file_path,
                            "file_id": existing_file_by_hash.id,
                            "action": "updated",
                            "status": "success",
                        }
                    )
                    continue

                # File doesn't exist, check if file actually exists on disk
                if not os.path.exists(real_file_path):
                    results.append(
                        {
                            "file_path": file_request.file_path,
                            "action": "error",
                            "status": "error",
                            "error": "File not found on disk",
                        }
                    )
                    continue

                # Read file content to verify hash
                with open(real_file_path, "rb") as f:
                    file_content = f.read()

                actual_hash = generate_file_hash(file_content)
                if actual_hash != file_request.file_hash:
                    results.append(
                        {
                            "file_path": file_request.file_path,
                            "action": "error",
                            "status": "error",
                            "error": "File hash mismatch - file may have changed",
                        }
                    )
                    continue

                # Generate summary for supported file types
                summary = ""
                if file_request.file_name.lower().endswith(".pdf"):
                    try:
                        file_contents = read_pdf_file(real_file_path)
                        summary = await lm.summarize_text(text="\n".join(file_contents))
                    except Exception as e:
                        print(f"Failed to process PDF: {e}")
                        summary = "Failed to process PDF content"

                # Create new file entry
                db_file = FileModel(
                    user_id=file_request.user_id,
                    folder_id=file_request.folder_id,
                    file_name=file_request.file_name,
                    file_path=file_request.file_path,
                    file_summary=summary,
                    file_hash=file_request.file_hash,
                    stored_path=file_request.file_path,
                )

                db.add(db_file)
                db.flush()  # Get the ID without committing

                results.append(
                    {
                        "file_path": file_request.file_path,
                        "file_id": db_file.id,
                        "action": "created",
                        "status": "success",
                    }
                )

            except Exception as e:
                print(f"Bulk sync item error: {type(e).__name__} - {str(e)}")
                results.append(
                    {
                        "file_path": file_request.file_path,
                        "action": "error",
                        "status": "error",
                        "error": "Failed to sync file",
                    }
                )

        # Commit all successful operations
        db.commit()

        # Count results
        created_count = len([r for r in results if r["action"] == "created"])
        updated_count = len([r for r in results if r["action"] == "updated"])
        content_updated_count = len([r for r in results if r["action"] == "content_updated"])
        existing_count = len([r for r in results if r["action"] == "exists"])
        error_count = len([r for r in results if r["action"] == "error"])

        return {
            "message": "Bulk sync completed",
            "summary": {
                "created": created_count,
                "updated": updated_count,
                "content_updated": content_updated_count,
                "existing": existing_count,
                "errors": error_count,
                "total": len(results),
            },
            "results": results,
        }

    except HTTPException:
        # Re-raise HTTPExceptions as-is
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        print(f"Bulk sync error: {type(e).__name__} - {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to bulk sync files")
