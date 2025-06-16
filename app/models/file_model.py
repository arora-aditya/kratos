from __future__ import annotations
from sqlalchemy import Column, ForeignKey, Integer, String, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime

# Import Base from database
from app.database import Base

# Import User model to resolve circular import
from app.models.user_model import User


class File(Base):
    """
    SQLAlchemy model for storing file metadata
    """

    __tablename__ = "files"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=False)
    file_name = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_summary = Column(String, nullable=True)
    file_hash = Column(String, nullable=False)
    stored_path = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Unique constraint to prevent duplicate file paths within the same folder for the same user
    __table_args__ = (
        UniqueConstraint('user_id', 'folder_id', 'file_path', name='uq_user_folder_path'),
    )

    # Relationship to User model
    user = relationship("User", back_populates="files")

    # Relationship to Folder model
    folder = relationship('Folder', back_populates='files')

    # Relationship to ActionLog model
    action_logs = relationship("ActionLog", back_populates="file")

    def __repr__(self):
        return f"<File(id={self.id}, name={self.file_name}, user_id={self.user_id}, folder_id={self.folder_id})>"
