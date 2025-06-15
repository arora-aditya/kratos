from __future__ import annotations
from sqlalchemy import Column, ForeignKey, Integer, String, DateTime, Enum, Index
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

# Import Base from database
from app.database import Base

# Handle JSON column type compatibility
try:
    from sqlalchemy import JSON
except ImportError:
    from sqlalchemy import Text as JSON


class ActionType(enum.Enum):
    """Enum for action types"""
    MOVE = "MOVE"
    CATEGORIZE = "CATEGORIZE"
    RENAME = "RENAME"
    DELETE = "DELETE"
    COPY = "COPY"


class ActionStatus(enum.Enum):
    """Enum for action status"""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    EXECUTED = "EXECUTED"
    FAILED = "FAILED"
    UNDONE = "UNDONE"


class ActionLog(Base):
    """
    SQLAlchemy model for storing file action logs
    """

    __tablename__ = "action_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    file_id = Column(Integer, ForeignKey("files.id"), nullable=False)
    rule_id = Column(Integer, ForeignKey("rules.id"), nullable=True)  # nullable for manual actions
    action_type = Column(Enum(ActionType), nullable=False)
    old_path = Column(String, nullable=False)  # Original file path
    new_path = Column(String, nullable=True)  # New file path (nullable)
    metadata = Column(JSON, nullable=True)  # JSON field for additional action data
    status = Column(Enum(ActionStatus), nullable=False, default=ActionStatus.PENDING)
    executed_at = Column(DateTime, nullable=True)  # Timestamp when action was performed
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Add indexes for frequently queried fields
    __table_args__ = (
        Index('idx_actionlog_user_status', 'user_id', 'status'),
        Index('idx_actionlog_file_id', 'file_id'),
        Index('idx_actionlog_rule_id', 'rule_id'),
        Index('idx_actionlog_action_type', 'action_type'),
        Index('idx_actionlog_created_at', 'created_at'),
    )

    # Relationship to User model
    user = relationship("User", back_populates="action_logs")

    # Relationship to File model
    file = relationship("File", back_populates="action_logs")

    # Relationship to Rule model
    rule = relationship("Rule", back_populates="action_logs")

    def __repr__(self):
        return f"<ActionLog(id={self.id}, action_type={self.action_type.value}, status={self.status.value}, file_id={self.file_id})>"