import pytest
import json
import os
from pathlib import Path
from datetime import datetime
from agent.task_manager import TaskManager


@pytest.fixture
def tmp_tasks_file(tmp_path):
    """Create a temporary tasks.json file for testing."""
    tasks_file = tmp_path / "tasks.json"
    tasks_file.write_text(json.dumps({"tasks": []}))
    return str(tasks_file)


@pytest.fixture
def task_manager(tmp_tasks_file):
    """Create a TaskManager instance with a temporary tasks file."""
    return TaskManager(tasks_file=tmp_tasks_file)


class TestTaskManagerInitialization:
    def test_task_manager_initialization(self, tmp_tasks_file):
        """TM initializes from JSON."""
        tm = TaskManager(tasks_file=tmp_tasks_file)
        assert tm is not None
        assert isinstance(tm.tasks, list)
        assert len(tm.tasks) == 0


class TestCreateTask:
    def test_create_escalation_task(self, task_manager):
        """Creates task with all fields."""
        task = task_manager.create_task(
            task_type="escalation",
            customer_name="Max Müller",
            customer_phone="+491234567890",
            query="Was ist Investment Force?",
            status="open",
            priority="normal",
            notes="Initial escalation"
        )

        assert task is not None
        assert "id" in task
        assert task["task_type"] == "escalation"
        assert task["customer_name"] == "Max Müller"
        assert task["customer_phone"] == "+491234567890"
        assert task["query"] == "Was ist Investment Force?"
        assert task["status"] == "open"
        assert task["priority"] == "normal"
        assert task["notes"] == "Initial escalation"
        assert "created_date" in task
        assert "updated_date" in task


class TestTaskPersistence:
    def test_task_persistence(self, task_manager, tmp_tasks_file):
        """Tasks saved to JSON."""
        task = task_manager.create_task(
            task_type="escalation",
            customer_name="John Doe",
            customer_phone="+491111111111",
            query="Test query"
        )

        # Create new manager instance to verify persistence
        tm2 = TaskManager(tasks_file=tmp_tasks_file)
        assert len(tm2.tasks) == 1
        assert tm2.tasks[0]["id"] == task["id"]
        assert tm2.tasks[0]["customer_name"] == "John Doe"


class TestGetTasks:
    def test_get_open_tasks(self, task_manager):
        """Filters by status."""
        task_manager.create_task(
            task_type="escalation",
            customer_name="Alice",
            customer_phone="+491111111111",
            query="Query 1",
            status="open"
        )
        task_manager.create_task(
            task_type="escalation",
            customer_name="Bob",
            customer_phone="+492222222222",
            query="Query 2",
            status="closed"
        )
        task_manager.create_task(
            task_type="escalation",
            customer_name="Charlie",
            customer_phone="+493333333333",
            query="Query 3",
            status="open"
        )

        open_tasks = task_manager.get_tasks(status="open")
        assert len(open_tasks) == 2
        assert all(t["status"] == "open" for t in open_tasks)


class TestUpdateTask:
    def test_update_task_status(self, task_manager):
        """Updates task status."""
        task = task_manager.create_task(
            task_type="escalation",
            customer_name="Test",
            customer_phone="+491234567890",
            query="Test",
            status="open"
        )

        updated = task_manager.update_task(
            task_id=task["id"],
            status="in_progress"
        )

        assert updated["status"] == "in_progress"
        assert updated["updated_date"] != task["created_date"]


class TestGetSpecificTask:
    def test_get_specific_task(self, task_manager):
        """Retrieves by ID."""
        task = task_manager.create_task(
            task_type="escalation",
            customer_name="Test",
            customer_phone="+491234567890",
            query="Test"
        )

        retrieved = task_manager.get_task(task["id"])
        assert retrieved is not None
        assert retrieved["id"] == task["id"]
        assert retrieved["customer_name"] == "Test"


class TestCloseTask:
    def test_close_task_with_resolution(self, task_manager):
        """Closes task with notes."""
        task = task_manager.create_task(
            task_type="escalation",
            customer_name="Test",
            customer_phone="+491234567890",
            query="Test",
            status="open"
        )

        closed = task_manager.close_task(
            task_id=task["id"],
            resolution="Issue resolved"
        )

        assert closed["status"] == "closed"
        assert "Issue resolved" in closed["notes"]


class TestGetStatistics:
    def test_get_statistics(self, task_manager):
        """Returns task stats."""
        task_manager.create_task(
            task_type="escalation",
            customer_name="Alice",
            customer_phone="+491111111111",
            query="Query 1",
            status="open",
            priority="high"
        )
        task_manager.create_task(
            task_type="escalation",
            customer_name="Bob",
            customer_phone="+492222222222",
            query="Query 2",
            status="open",
            priority="normal"
        )
        task_manager.create_task(
            task_type="escalation",
            customer_name="Charlie",
            customer_phone="+493333333333",
            query="Query 3",
            status="closed",
            priority="normal"
        )

        stats = task_manager.get_statistics()

        assert stats["total_tasks"] == 3
        assert stats["open_tasks"] == 2
        assert stats["high_priority_open"] == 1
        assert stats["closed_tasks"] == 1


class TestTaskTimestamp:
    def test_task_has_timestamp(self, task_manager):
        """Tasks have created_date, updated_date."""
        task = task_manager.create_task(
            task_type="escalation",
            customer_name="Test",
            customer_phone="+491234567890",
            query="Test"
        )

        assert "created_date" in task
        assert "updated_date" in task

        # Verify ISO 8601 format
        try:
            datetime.fromisoformat(task["created_date"])
            datetime.fromisoformat(task["updated_date"])
        except ValueError:
            pytest.fail("Timestamps are not in ISO 8601 format")
