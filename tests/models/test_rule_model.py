import pytest
from sqlalchemy.orm import Session

from app.models.rule_model import Rule
from app.models.user_model import User
from app.models.folder_model import Folder


class TestRuleModel:
    """Test Rule model functionality"""

    def test_create_rule(self, db: Session, test_user: User, test_folder: Folder):
        """Test creating a rule with all required fields"""
        rule = Rule(
            user_id=test_user.id,
            folder_id=test_folder.id,
            name="Test Rule",
            description="A test rule for validation",
            conditions={"filename_pattern": "*.pdf", "keywords": ["important"]},
            action={"move_to_folder": "/archive"},
            priority=1,
            active=True
        )
        
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        assert rule.id is not None
        assert rule.user_id == test_user.id
        assert rule.folder_id == test_folder.id
        assert rule.name == "Test Rule"
        assert rule.description == "A test rule for validation"
        assert rule.conditions == {"filename_pattern": "*.pdf", "keywords": ["important"]}
        assert rule.action == {"move_to_folder": "/archive"}
        assert rule.priority == 1
        assert rule.active is True
        assert rule.created_at is not None
        assert rule.updated_at is not None

    def test_create_global_rule(self, db: Session, test_user: User):
        """Test creating a global rule (no folder_id)"""
        rule = Rule(
            user_id=test_user.id,
            folder_id=None,  # Global rule
            name="Global Rule",
            conditions={"file_size": "> 10MB"},
            action={"compress": True},
            priority=5
        )
        
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        assert rule.id is not None
        assert rule.user_id == test_user.id
        assert rule.folder_id is None
        assert rule.name == "Global Rule"
        assert rule.active is True  # Default value

    def test_rule_relationships(self, db: Session, test_user: User, test_folder: Folder):
        """Test Rule model relationships"""
        rule = Rule(
            user_id=test_user.id,
            folder_id=test_folder.id,
            name="Relationship Test",
            conditions={"test": True},
            action={"test": True}
        )
        
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        # Test relationships
        assert rule.user == test_user
        assert rule.folder == test_folder
        assert rule in test_user.rules
        assert rule in test_folder.rules

    def test_rule_repr(self, db: Session, test_user: User):
        """Test Rule model string representation"""
        rule = Rule(
            user_id=test_user.id,
            name="Test Rule",
            conditions={"test": True},
            action={"test": True}
        )
        
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        expected = f"<Rule(id={rule.id}, name=Test Rule, user_id={test_user.id}, active=True)>"
        assert str(rule) == expected