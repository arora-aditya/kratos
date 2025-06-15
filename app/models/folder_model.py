from __future__ import annotations

from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

# Import Base from database
from app.database import Base


class Folder(Base):
    """
    SQLAlchemy model for storing folder metadata
    """

    __tablename__ = "folders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    folder_name = Column(String, nullable=False)
    folder_path = Column(String, nullable=False)

    # Relationship to User model
    user = relationship("User", back_populates="folders")

    # Relationship to File model
    files = relationship("File", back_populates="folder")

    # Relationship to Rule model (for folder-specific rules)
    rules = relationship("Rule", back_populates="folder")

    def __repr__(self):
        return (
            f"<Folder(id={self.id}, name={self.folder_name}, user_id={self.user_id})>"
        )
