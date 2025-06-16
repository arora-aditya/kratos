import pytest
from sqlalchemy.orm import Session

from app.models.rule_model import Rule
from app.models.action_log_model import ActionLog, ActionType
from app.models.user_model import User
from app.models.folder_model import Folder
from app.models.file_model import File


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