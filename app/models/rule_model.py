from __future__ import annotations
from sqlalchemy import Column, ForeignKey, Integer, String, Boolean, DateTime, Index
from sqlalchemy.orm import relationship
from datetime import datetime

# Import Base from database
from app.database import Base

# Handle JSON column type compatibility
try:
    from sqlalchemy import JSON
except ImportError:
    from sqlalchemy import Text as JSON


class Rule(Base):
    """
    SQLAlchemy model for storing file categorization rules
    """

    __tablename__ = "rules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=True)  # nullable for global rules
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    conditions = Column(JSON, nullable=False)  # JSON field for rule logic
    action = Column(JSON, nullable=False)  # JSON field for action to take
    priority = Column(Integer, nullable=False, default=0)  # Integer for rule evaluation order
    active = Column(Boolean, nullable=False, default=True)  # Boolean flag to enable/disable
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Add indexes for frequently queried fields
    __table_args__ = (
        Index('idx_rule_user_active', 'user_id', 'active'),
        Index('idx_rule_folder_active', 'folder_id', 'active'),
        Index('idx_rule_priority', 'priority'),
    )

    # Relationship to User model
    user = relationship("User", back_populates="rules")

    # Relationship to Folder model
    folder = relationship("Folder", back_populates="rules")

    # Relationship to ActionLog model
    action_logs = relationship("ActionLog", back_populates="rule")

    def __repr__(self):
        return f"<Rule(id={self.id}, name={self.name}, user_id={self.user_id}, active={self.active})>"