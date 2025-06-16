from __future__ import annotations
from sqlalchemy import Column, ForeignKey, Integer, String, DateTime, Boolean, JSON, Index
from sqlalchemy.orm import relationship
from datetime import datetime

# Import Base from database
from app.database import Base


class Rule(Base):
    """
    SQLAlchemy model for storing rules for file categorization and organization
    """

    __tablename__ = "rules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=True)  # nullable for global rules
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    conditions = Column(JSON, nullable=False)  # JSON field storing rule logic
    action = Column(JSON, nullable=False)  # JSON field storing action to take
    priority = Column(Integer, nullable=False, default=0)  # Integer for rule evaluation order
    active = Column(Boolean, nullable=False, default=True)  # Boolean flag to enable/disable rule
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Indexes for frequently queried fields
    __table_args__ = (
        Index('ix_rules_user_id_active', 'user_id', 'active'),
        Index('ix_rules_priority', 'priority'),
        Index('ix_rules_folder_id', 'folder_id'),
    )

    # Relationship to User model
    user = relationship("User", back_populates="rules")

    # Relationship to Folder model (nullable for global rules)
    folder = relationship("Folder", back_populates="rules")

    # Relationship to ActionLog model
    action_logs = relationship("ActionLog", back_populates="rule")

    def __repr__(self):
        return f"<Rule(id={self.id}, name={self.name}, user_id={self.user_id}, active={self.active})>"