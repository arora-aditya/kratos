from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user_model import User

router = APIRouter(tags=["users"])


class UserCreateData(BaseModel):
    username: str


@router.post("/")
def create_user(data: UserCreateData, db: Session = Depends(get_db)):
    """
    Create a new user
    """
    # Check if user already exists
    existing_user = db.query(User).filter(User.username == data.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")

    # Create new user
    new_user = User(username=data.username)

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user
