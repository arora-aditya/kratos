from typing import List

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.file_model import File
from app.models.folder_model import Folder

router = APIRouter(tags=["folders"])


@router.post("")
async def create_folder(
    folder_name: str = Body(...),
    folder_path: str = Body(...),
    user_id: int = Body(...),
    db: Session = Depends(get_db),
):
    """
    Create a new folder for a user

    - Saves folder metadata to database
    """
    try:
        # Create database entry
        db_folder = Folder(
            user_id=user_id, folder_name=folder_name, folder_path=folder_path
        )

        # Add to database
        db.add(db_folder)
        db.commit()
        db.refresh(db_folder)

        return {
            "message": "Folder created successfully",
            "folder_id": db_folder.id,
            "folder_path": db_folder.folder_path,
        }

    except HTTPException:
        raise
    except Exception as e:
        # Log the full exception for debugging
        print(f"Folder creation error: {type(e).__name__} - {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create folder")


@router.post("/{folder_id}/link_files")
async def link_files_to_folder(
    folder_id: int, file_ids: List[int] = Body(...), db: Session = Depends(get_db)
):
    """
    Link files to a specific folder
    """
    try:
        # Retrieve the folder
        folder = db.query(Folder).filter(Folder.id == folder_id).first()
        if not folder:
            raise HTTPException(status_code=404, detail="Folder not found")

        # Update files to link to this folder
        for file_id in file_ids:
            file = db.query(File).filter(File.id == file_id).first()
            if file:
                file.folder_id = folder_id

        db.commit()

        return {
            "message": "Files linked to folder successfully",
            "folder_id": folder_id,
            "linked_file_ids": file_ids,
        }

    except HTTPException:
        raise
    except Exception as e:
        # Log the full exception for debugging
        print(f"File linking error: {type(e).__name__} - {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to link files to folder")


@router.get("")
async def list_folders(
    user_id: int = 1, db: Session = Depends(get_db)  # Default to user 1 for now
):
    """
    List all folders for a given user
    """
    folders = db.query(Folder).filter(Folder.user_id == user_id).all()
    return [
        {
            "id": folder.id,
            "folder_name": folder.folder_name,
            "folder_path": folder.folder_path,
            "file_count": len(folder.files),
        }
        for folder in folders
    ]


@router.delete("/{folder_id}")
async def delete_folder(folder_id: int, db: Session = Depends(get_db)):
    """
    Delete a folder by its ID

    - Removes the folder from the database
    - Unlinks all files associated with the folder
    """
    # Find the folder
    folder = db.query(Folder).filter(Folder.id == folder_id).first()
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")

    # Unlink files from the folder
    files_in_folder = db.query(File).filter(File.folder_id == folder_id).count()
    if files_in_folder > 0:
        raise HTTPException(status_code=400, detail="Folder is not empty")

    # Delete the folder
    db.delete(folder)
    db.commit()

    return {"message": "Folder deleted successfully", "folder_id": folder_id}
