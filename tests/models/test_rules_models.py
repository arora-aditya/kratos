import pytest
from sqlalchemy.orm import Session
from datetime import datetime

from app.models import Rule, ActionLog, ActionType, ActionStatus, User, Folder, File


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


class TestActionLogModel:
    """Test ActionLog model functionality"""

    def test_create_action_log_with_rule(self, db: Session, test_user: User, test_folder: Folder):
        """Test creating an action log with a rule"""
        # First create a file and rule
        file = File(
            user_id=test_user.id,
            folder_id=test_folder.id,
            file_name="test.pdf",
            file_path="/tmp/test.pdf",
            file_hash="abc123",
            stored_path="/storage/test.pdf"
        )
        db.add(file)
        db.commit()
        db.refresh(file)
        
        rule = Rule(
            user_id=test_user.id,
            folder_id=test_folder.id,
            name="Test Rule",
            conditions={"test": True},
            action={"test": True}
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        # Create action log
        action_log = ActionLog(
            user_id=test_user.id,
            file_id=file.id,
            rule_id=rule.id,
            action_type=ActionType.MOVE,
            old_path="/tmp/test.pdf",
            new_path="/archive/test.pdf",
            action_metadata={"reason": "rule_triggered"},
            status=ActionStatus.PENDING
        )
        
        db.add(action_log)
        db.commit()
        db.refresh(action_log)
        
        assert action_log.id is not None
        assert action_log.user_id == test_user.id
        assert action_log.file_id == file.id
        assert action_log.rule_id == rule.id
        assert action_log.action_type == ActionType.MOVE
        assert action_log.old_path == "/tmp/test.pdf"
        assert action_log.new_path == "/archive/test.pdf"
        assert action_log.action_metadata == {"reason": "rule_triggered"}
        assert action_log.status == ActionStatus.PENDING
        assert action_log.executed_at is None
        assert action_log.created_at is not None

    def test_create_manual_action_log(self, db: Session, test_user: User, test_folder: Folder):
        """Test creating a manual action log (no rule)"""
        # Create a file first
        file = File(
            user_id=test_user.id,
            folder_id=test_folder.id,
            file_name="manual.pdf",
            file_path="/tmp/manual.pdf",
            file_hash="def456",
            stored_path="/storage/manual.pdf"
        )
        db.add(file)
        db.commit()
        db.refresh(file)
        
        # Create manual action log
        action_log = ActionLog(
            user_id=test_user.id,
            file_id=file.id,
            rule_id=None,  # Manual action
            action_type=ActionType.RENAME,
            old_path="/tmp/manual.pdf",
            new_path="/tmp/renamed.pdf",
            status=ActionStatus.EXECUTED,
            executed_at=datetime.utcnow()
        )
        
        db.add(action_log)
        db.commit()
        db.refresh(action_log)
        
        assert action_log.id is not None
        assert action_log.rule_id is None
        assert action_log.action_type == ActionType.RENAME
        assert action_log.status == ActionStatus.EXECUTED
        assert action_log.executed_at is not None

    def test_action_log_relationships(self, db: Session, test_user: User, test_folder: Folder):
        """Test ActionLog model relationships"""
        # Create dependencies
        file = File(
            user_id=test_user.id,
            folder_id=test_folder.id,
            file_name="test.pdf",
            file_path="/tmp/test.pdf",
            file_hash="ghi789",
            stored_path="/storage/test.pdf"
        )
        db.add(file)
        db.commit()
        db.refresh(file)
        
        rule = Rule(
            user_id=test_user.id,
            name="Test Rule",
            conditions={"test": True},
            action={"test": True}
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        action_log = ActionLog(
            user_id=test_user.id,
            file_id=file.id,
            rule_id=rule.id,
            action_type=ActionType.CATEGORIZE,
            old_path="/tmp/test.pdf"
        )
        
        db.add(action_log)
        db.commit()
        db.refresh(action_log)
        
        # Test relationships
        assert action_log.user == test_user
        assert action_log.file == file
        assert action_log.rule == rule
        assert action_log in test_user.action_logs
        assert action_log in file.action_logs
        assert action_log in rule.action_logs

    def test_action_log_enums(self, db: Session, test_user: User, test_folder: Folder):
        """Test ActionLog enum values"""
        # Create a file first
        file = File(
            user_id=test_user.id,
            folder_id=test_folder.id,
            file_name="enum_test.pdf",
            file_path="/tmp/enum_test.pdf",
            file_hash="jkl012",
            stored_path="/storage/enum_test.pdf"
        )
        db.add(file)
        db.commit()
        db.refresh(file)
        
        # Test all action types
        for action_type in ActionType:
            action_log = ActionLog(
                user_id=test_user.id,
                file_id=file.id,
                action_type=action_type,
                old_path="/tmp/enum_test.pdf"
            )
            db.add(action_log)
            db.commit()
            db.refresh(action_log)
            assert action_log.action_type == action_type
            
        # Test all status types
        for status in ActionStatus:
            action_log = ActionLog(
                user_id=test_user.id,
                file_id=file.id,
                action_type=ActionType.MOVE,
                old_path="/tmp/enum_test.pdf",
                status=status
            )
            db.add(action_log)
            db.commit()
            db.refresh(action_log)
            assert action_log.status == status

    def test_action_log_repr(self, db: Session, test_user: User, test_folder: Folder):
        """Test ActionLog model string representation"""
        file = File(
            user_id=test_user.id,
            folder_id=test_folder.id,
            file_name="repr_test.pdf",
            file_path="/tmp/repr_test.pdf",
            file_hash="mno345",
            stored_path="/storage/repr_test.pdf"
        )
        db.add(file)
        db.commit()
        db.refresh(file)
        
        action_log = ActionLog(
            user_id=test_user.id,
            file_id=file.id,
            action_type=ActionType.DELETE,
            old_path="/tmp/repr_test.pdf",
            status=ActionStatus.FAILED
        )
        
        db.add(action_log)
        db.commit()
        db.refresh(action_log)
        
        expected = f"<ActionLog(id={action_log.id}, action_type=DELETE, file_id={file.id}, status=FAILED)>"
        assert str(action_log) == expected


class TestModelIntegration:
    """Test integration between models"""

    def test_cascading_relationships(self, db: Session, test_user: User, test_folder: Folder):
        """Test that relationships work correctly together"""
        # Create a rule
        rule = Rule(
            user_id=test_user.id,
            folder_id=test_folder.id,
            name="Integration Test",
            conditions={"test": True},
            action={"test": True}
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        # Create a file
        file = File(
            user_id=test_user.id,
            folder_id=test_folder.id,
            file_name="integration.pdf",
            file_path="/tmp/integration.pdf",
            file_hash="pqr678",
            stored_path="/storage/integration.pdf"
        )
        db.add(file)
        db.commit()
        db.refresh(file)
        
        # Create action log
        action_log = ActionLog(
            user_id=test_user.id,
            file_id=file.id,
            rule_id=rule.id,
            action_type=ActionType.MOVE,
            old_path="/tmp/integration.pdf",
            new_path="/processed/integration.pdf"
        )
        db.add(action_log)
        db.commit()
        db.refresh(action_log)
        
        # Verify all relationships are working
        assert len(test_user.rules) >= 1
        assert len(test_user.action_logs) >= 1
        assert len(test_user.files) >= 1
        assert len(test_folder.rules) >= 1
        assert len(test_folder.files) >= 1
        assert len(file.action_logs) >= 1
        assert len(rule.action_logs) >= 1
        
        # Check bidirectional relationships
        assert action_log.user == test_user
        assert action_log.file == file
        assert action_log.rule == rule
        assert rule.user == test_user
        assert rule.folder == test_folder
        assert file.user == test_user
        assert file.folder == test_folder