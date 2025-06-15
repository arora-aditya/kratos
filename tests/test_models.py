import pytest
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.user_model import User
from app.models.folder_model import Folder
from app.models.file_model import File
from app.models.rule_model import Rule
from app.models.action_log_model import ActionLog, ActionType, ActionStatus


class TestRuleModel:
    """Test cases for Rule model"""

    def test_create_rule(self, db: Session, test_user: User, test_folder: Folder):
        """Test creating a new rule"""
        rule = Rule(
            user_id=test_user.id,
            folder_id=test_folder.id,
            name="Test Rule",
            description="A test rule for categorization",
            conditions={"file_type": "pdf", "size_gt": 1000},
            action={"move_to_folder": "documents"},
            priority=1,
            active=True
        )
        
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        assert rule.id is not None
        assert rule.name == "Test Rule"
        assert rule.user_id == test_user.id
        assert rule.folder_id == test_folder.id
        assert rule.conditions == {"file_type": "pdf", "size_gt": 1000}
        assert rule.action == {"move_to_folder": "documents"}
        assert rule.priority == 1
        assert rule.active is True
        assert rule.created_at is not None
        assert rule.updated_at is not None

    def test_create_global_rule(self, db: Session, test_user: User):
        """Test creating a global rule (folder_id is None)"""
        rule = Rule(
            user_id=test_user.id,
            folder_id=None,  # Global rule
            name="Global Rule",
            description="A global rule",
            conditions={"file_name_contains": "important"},
            action={"add_tag": "important"},
            priority=5
        )
        
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        assert rule.id is not None
        assert rule.folder_id is None
        assert rule.name == "Global Rule"
        assert rule.active is True  # Default value

    def test_rule_relationships(self, db: Session, test_user: User, test_folder: Folder):
        """Test rule relationships to user and folder"""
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
        
        # Test relationship to user
        assert rule.user.id == test_user.id
        assert rule.user.username == test_user.username
        
        # Test relationship to folder
        assert rule.folder.id == test_folder.id
        assert rule.folder.folder_name == test_folder.folder_name

    def test_rule_repr(self, db: Session, test_user: User):
        """Test rule string representation"""
        rule = Rule(
            user_id=test_user.id,
            name="Test Repr",
            conditions={},
            action={}
        )
        
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        repr_str = repr(rule)
        assert "Rule" in repr_str
        assert str(rule.id) in repr_str
        assert "Test Repr" in repr_str
        assert str(test_user.id) in repr_str


class TestActionLogModel:
    """Test cases for ActionLog model"""

    def test_create_action_log_with_rule(self, db: Session, test_user: User, test_folder: Folder):
        """Test creating an action log with an associated rule"""
        # First create a file and rule
        file = File(
            user_id=test_user.id,
            folder_id=test_folder.id,
            file_name="test.txt",
            file_path="/test/path/test.txt",
            file_hash="abcd1234",
            stored_path="/stored/test.txt"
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
            old_path="/old/path/test.txt",
            new_path="/new/path/test.txt",
            metadata={"reason": "rule triggered"},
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
        assert action_log.old_path == "/old/path/test.txt"
        assert action_log.new_path == "/new/path/test.txt"
        assert action_log.metadata == {"reason": "rule triggered"}
        assert action_log.status == ActionStatus.PENDING
        assert action_log.created_at is not None
        assert action_log.executed_at is None

    def test_create_action_log_manual(self, db: Session, test_user: User, test_folder: Folder):
        """Test creating a manual action log (rule_id is None)"""
        # Create a file
        file = File(
            user_id=test_user.id,
            folder_id=test_folder.id,
            file_name="manual.txt",
            file_path="/manual/path/manual.txt",
            file_hash="manual1234",
            stored_path="/stored/manual.txt"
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
            old_path="/old/manual.txt",
            new_path="/new/renamed.txt",
            status=ActionStatus.EXECUTED,
            executed_at=datetime.utcnow()
        )
        
        db.add(action_log)
        db.commit()
        db.refresh(action_log)
        
        assert action_log.rule_id is None
        assert action_log.action_type == ActionType.RENAME
        assert action_log.status == ActionStatus.EXECUTED
        assert action_log.executed_at is not None

    def test_action_log_relationships(self, db: Session, test_user: User, test_folder: Folder):
        """Test action log relationships to user, file, and rule"""
        # Create dependencies
        file = File(
            user_id=test_user.id,
            folder_id=test_folder.id,
            file_name="rel_test.txt",
            file_path="/rel/test.txt",
            file_hash="rel1234",
            stored_path="/stored/rel_test.txt"
        )
        db.add(file)
        db.commit()
        db.refresh(file)
        
        rule = Rule(
            user_id=test_user.id,
            name="Rel Test Rule",
            conditions={},
            action={}
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)
        
        action_log = ActionLog(
            user_id=test_user.id,
            file_id=file.id,
            rule_id=rule.id,
            action_type=ActionType.CATEGORIZE,
            old_path="/old/path",
            status=ActionStatus.APPROVED
        )
        
        db.add(action_log)
        db.commit()
        db.refresh(action_log)
        
        # Test relationships
        assert action_log.user.id == test_user.id
        assert action_log.file.id == file.id
        assert action_log.file.file_name == "rel_test.txt"
        assert action_log.rule.id == rule.id
        assert action_log.rule.name == "Rel Test Rule"

    def test_action_type_enum(self):
        """Test ActionType enum values"""
        assert ActionType.MOVE.value == "MOVE"
        assert ActionType.CATEGORIZE.value == "CATEGORIZE"
        assert ActionType.RENAME.value == "RENAME"
        assert ActionType.DELETE.value == "DELETE"
        assert ActionType.COPY.value == "COPY"

    def test_action_status_enum(self):
        """Test ActionStatus enum values"""
        assert ActionStatus.PENDING.value == "PENDING"
        assert ActionStatus.APPROVED.value == "APPROVED"
        assert ActionStatus.EXECUTED.value == "EXECUTED"
        assert ActionStatus.FAILED.value == "FAILED"
        assert ActionStatus.UNDONE.value == "UNDONE"

    def test_action_log_repr(self, db: Session, test_user: User, test_folder: Folder):
        """Test action log string representation"""
        file = File(
            user_id=test_user.id,
            folder_id=test_folder.id,
            file_name="repr_test.txt",
            file_path="/repr/test.txt",
            file_hash="repr1234",
            stored_path="/stored/repr_test.txt"
        )
        db.add(file)
        db.commit()
        db.refresh(file)
        
        action_log = ActionLog(
            user_id=test_user.id,
            file_id=file.id,
            action_type=ActionType.MOVE,
            old_path="/old/path",
            status=ActionStatus.PENDING
        )
        
        db.add(action_log)
        db.commit()
        db.refresh(action_log)
        
        repr_str = repr(action_log)
        assert "ActionLog" in repr_str
        assert str(action_log.id) in repr_str
        assert "MOVE" in repr_str
        assert "PENDING" in repr_str
        assert str(file.id) in repr_str