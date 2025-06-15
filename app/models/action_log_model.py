from __future__ import annotations
from enum import Enum
from sqlalchemy import Column, ForeignKey, Integer, String, DateTime, JSON, Index
from sqlalchemy.orm import relationship
from sqlalchemy.types import Enum as SQLEnum
from datetime import datetime

# Import Base from database
from app.database import Base


class ActionType(Enum):
    """Enum for action types in ActionLog"""
    MOVE = "MOVE"
    CATEGORIZE = "CATEGORIZE"
    RENAME = "RENAME"
    DELETE = "DELETE"
    COPY = "COPY"
    COMPRESS = "COMPRESS"
    EXTRACT = "EXTRACT"


class ActionStatus(Enum):
    """Enum for action status in ActionLog"""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    EXECUTED = "EXECUTED"
    FAILED = "FAILED"
    UNDONE = "UNDONE"


class ActionLog(Base):
    """
    SQLAlchemy model for storing action logs for file operations
    """

    __tablename__ = "action_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    file_id = Column(Integer, ForeignKey("files.id"), nullable=False)
    rule_id = Column(Integer, ForeignKey("rules.id"), nullable=True)  # nullable for manual actions
    action_type = Column(SQLEnum(ActionType), nullable=False)
    old_path = Column(String, nullable=False)
    new_path = Column(String, nullable=True)
    action_metadata = Column(JSON, nullable=True)  # JSON field for additional action data
    status = Column(SQLEnum(ActionStatus), nullable=False, default=ActionStatus.PENDING)
    executed_at = Column(DateTime, nullable=True)  # Timestamp when action was performed
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Indexes for frequently queried fields
    __table_args__ = (
        Index('ix_action_logs_user_id_status', 'user_id', 'status'),
        Index('ix_action_logs_file_id', 'file_id'),
        Index('ix_action_logs_rule_id', 'rule_id'),
        Index('ix_action_logs_action_type', 'action_type'),
        Index('ix_action_logs_created_at', 'created_at'),
    )

    # Relationship to User model
    user = relationship("User", back_populates="action_logs")

    # Relationship to File model
    file = relationship("File", back_populates="action_logs")

    # Relationship to Rule model (nullable for manual actions)
    rule = relationship("Rule", back_populates="action_logs")

    def __repr__(self):
        return f"<ActionLog(id={self.id}, action_type={self.action_type.value}, file_id={self.file_id}, status={self.status.value})>"