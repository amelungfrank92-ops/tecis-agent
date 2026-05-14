import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List


class TaskManager:
    """Manages escalation tasks with persistence to JSON."""

    def __init__(self, tasks_file: str = "./data/tasks.json"):
        """Initialize TaskManager from JSON file."""
        self.tasks_file = tasks_file
        self.tasks = self._load_tasks()

    def _load_tasks(self) -> List[Dict]:
        """Load tasks from JSON file."""
        try:
            with open(self.tasks_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("tasks", [])
        except FileNotFoundError:
            return []

    def _save_tasks(self) -> None:
        """Persist tasks to JSON file."""
        Path(self.tasks_file).parent.mkdir(parents=True, exist_ok=True)
        with open(self.tasks_file, "w", encoding="utf-8") as f:
            json.dump({"tasks": self.tasks}, f, indent=2, ensure_ascii=False)

    def create_task(
        self,
        task_type: str,
        customer_name: str,
        customer_phone: str,
        query: str,
        status: str = "open",
        priority: str = "normal",
        notes: Optional[str] = None,
    ) -> Dict:
        """Create a new task.

        Args:
            task_type: Type of task (e.g., "escalation")
            customer_name: Customer name
            customer_phone: Customer phone number
            query: Customer query/issue
            status: Task status (default: "open")
            priority: Task priority (default: "normal")
            notes: Optional notes

        Returns:
            The created task dictionary
        """
        now = datetime.now().isoformat()
        task = {
            "id": str(uuid.uuid4()),
            "task_type": task_type,
            "customer_name": customer_name,
            "customer_phone": customer_phone,
            "query": query,
            "status": status,
            "priority": priority,
            "notes": notes or "",
            "created_date": now,
            "updated_date": now,
        }
        self.tasks.append(task)
        self._save_tasks()
        return task

    def get_task(self, task_id: str) -> Optional[Dict]:
        """Get a specific task by ID.

        Args:
            task_id: The task ID

        Returns:
            The task dictionary or None if not found
        """
        for task in self.tasks:
            if task["id"] == task_id:
                return task
        return None

    def get_tasks(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        customer_phone: Optional[str] = None,
    ) -> List[Dict]:
        """Get tasks filtered by status, priority, or customer_phone.

        Args:
            status: Filter by status (e.g., "open")
            priority: Filter by priority (e.g., "high")
            customer_phone: Filter by customer phone

        Returns:
            List of matching tasks
        """
        filtered = self.tasks

        if status is not None:
            filtered = [t for t in filtered if t["status"] == status]

        if priority is not None:
            filtered = [t for t in filtered if t["priority"] == priority]

        if customer_phone is not None:
            filtered = [t for t in filtered if t["customer_phone"] == customer_phone]

        return filtered

    def update_task(
        self,
        task_id: str,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Dict:
        """Update a task.

        Args:
            task_id: The task ID
            status: New status
            priority: New priority
            notes: New notes

        Returns:
            The updated task dictionary
        """
        task = self.get_task(task_id)
        if task is None:
            raise ValueError(f"Task {task_id} not found")

        if status is not None:
            task["status"] = status

        if priority is not None:
            task["priority"] = priority

        if notes is not None:
            task["notes"] = notes

        task["updated_date"] = datetime.now().isoformat()
        self._save_tasks()
        return task

    def close_task(self, task_id: str, resolution: Optional[str] = None) -> Dict:
        """Close a task with optional resolution.

        Args:
            task_id: The task ID
            resolution: Resolution notes

        Returns:
            The closed task dictionary
        """
        task = self.get_task(task_id)
        if task is None:
            raise ValueError(f"Task {task_id} not found")

        task["status"] = "closed"
        if resolution:
            task["notes"] = task["notes"] + f"\nResolution: {resolution}"

        task["updated_date"] = datetime.now().isoformat()
        self._save_tasks()
        return task

    def get_statistics(self) -> Dict:
        """Get task statistics.

        Returns:
            Dictionary with task statistics
        """
        total = len(self.tasks)
        open_tasks = len([t for t in self.tasks if t["status"] == "open"])
        high_priority_open = len(
            [t for t in self.tasks if t["status"] == "open" and t["priority"] == "high"]
        )
        closed_tasks = len([t for t in self.tasks if t["status"] == "closed"])

        return {
            "total_tasks": total,
            "open_tasks": open_tasks,
            "high_priority_open": high_priority_open,
            "closed_tasks": closed_tasks,
        }
