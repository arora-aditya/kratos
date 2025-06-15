from datetime import datetime

from passlib.hash import bcrypt
from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.orm import relationship

# Import Base from database
from app.database import Base


class User(Base):
    """
    SQLAlchemy model for storing user information
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False, index=True)

    # Relationship to File model
    files = relationship("File", back_populates="user")

    # Relationship to Folder model
    folders = relationship("Folder", back_populates="user")

    # Relationship to Rule model
    rules = relationship("Rule", back_populates="user")

    # Relationship to ActionLog model
    action_logs = relationship("ActionLog", back_populates="user")

    def __repr__(self):
        return f"<User(id={self.id}, username={self.username})>"
