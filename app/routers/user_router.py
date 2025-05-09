from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user_model import User

router = APIRouter(prefix="", tags=["users"])


@router.post("/")
def create_user(username: str, db: Session = Depends(get_db)):
    """
    Create a new user
    """
    # Check if user already exists
    existing_user = db.query(User).filter(User.username == username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")

    # Create new user
    new_user = User(username=username)

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user
