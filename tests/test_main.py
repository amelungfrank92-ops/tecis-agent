"""
Test suite for Flask WhatsApp webhook server (TDD approach)
Tests cover: health check, webhook processing, customer verification, agent routing,
task escalation, Twilio responses, and admin endpoints
"""

import pytest
import json
import os
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

# Set up environment variables before importing agent.main
os.environ['TWILIO_ACCOUNT_SID'] = 'test-sid'
os.environ['TWILIO_AUTH_TOKEN'] = 'test-token'
os.environ['TWILIO_WHATSAPP_FROM'] = 'whatsapp:+1234567890'
os.environ['CLAUDE_API_KEY'] = 'test-key'
os.environ['KB_PATH'] = str(Path(__file__).parent.parent / "kb")
os.environ['CUSTOMER_WHITELIST_FILE'] = "./data/bestandskunden.json"
os.environ['TASK_FILE_PATH'] = "./data/tasks.json"

# Now import Flask app
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestWebhookHealth:
    """Test health check endpoint"""

    @pytest.fixture
    def client(self):
        """Create test client for Flask app"""
        # Import after env vars are set
        with patch('agent.main.twilio_client'):
            from agent.main import app
            app.config['TESTING'] = True
            return app.test_client()

    def test_webhook_health_check(self, client):
        """Test GET /health returns 200 with status info"""
        response = client.get('/health')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'ok'
        assert 'kb_documents' in data
        assert 'bestandskunden' in data
        assert 'open_tasks' in data
        assert isinstance(data['kb_documents'], int)
        assert isinstance(data['bestandskunden'], int)
        assert isinstance(data['open_tasks'], int)


class TestWebhookMessageProcessing:
    """Test webhook message processing"""

    @pytest.fixture
    def client(self):
        """Create test client for Flask app"""
        with patch('agent.main.twilio_client'):
            from agent.main import app
            app.config['TESTING'] = True
            return app.test_client()

    @pytest.fixture
    def setup_customers(self):
        """Set up test customer data"""
        import json
        from pathlib import Path

        # Create test data directory
        data_dir = Path(__file__).parent.parent / "data"
        data_dir.mkdir(exist_ok=True)

        # Create test customers file
        customers_file = data_dir / "test_bestandskunden.json"
        customers_data = {
            "bestandskunden": [
                {
                    "name": "Max Mustermann",
                    "phone": "+491234567890",
                    "whatsapp": True,
                    "added_date": "2024-01-01T00:00:00"
                },
                {
                    "name": "Erika Musterfrau",
                    "phone": "+491234567891",
                    "whatsapp": True,
                    "added_date": "2024-01-01T00:00:00"
                }
            ]
        }
        with open(customers_file, 'w', encoding='utf-8') as f:
            json.dump(customers_data, f)

        yield

        # Cleanup
        if customers_file.exists():
            customers_file.unlink()

    def test_webhook_post_with_valid_customer(self, client, setup_customers):
        """Test webhook accepts and processes message from known customer"""
        with patch('agent.main.twilio_client') as mock_twilio:
            with patch('agent.main.agent.answer_query') as mock_answer:
                mock_answer.return_value = "Dies ist eine Testantwort"
                mock_twilio.messages.create.return_value = Mock(sid="test-sid")

                # Simulate Twilio webhook POST
                response = client.post('/webhook', data={
                    'From': 'whatsapp:+491234567890',
                    'Body': 'Was ist eine Altersvorsorge?'
                })

                assert response.status_code == 200
                # Verify agent was called
                mock_answer.assert_called_once()
                # Verify Twilio was called to send response
                mock_twilio.messages.create.assert_called_once()

    def test_webhook_post_with_invalid_customer(self, client, setup_customers):
        """Test webhook rejects message from unknown customer"""
        response = client.post('/webhook', data={
            'From': 'whatsapp:+499999999999',  # Unknown number
            'Body': 'What is a pension plan?'
        })

        # Should return 403 Unauthorized
        assert response.status_code == 403

    def test_webhook_answer_from_kb(self, client, setup_customers):
        """Test webhook routes KB question to agent and sends response"""
        with patch('agent.main.twilio_client') as mock_twilio:
            with patch('agent.main.agent.answer_query') as mock_answer:
                test_answer = "Altersvorsorge ist die finanzielle Vorbereitung auf den Ruhestand."
                mock_answer.return_value = test_answer
                mock_twilio.messages.create.return_value = Mock(sid="test-sid")

                response = client.post('/webhook', data={
                    'From': 'whatsapp:+491234567890',
                    'Body': 'Erklären Sie mir Altersvorsorge'
                })

                assert response.status_code == 200
                # Verify agent received the query
                mock_answer.assert_called_once()
                # Verify Twilio sent the answer
                call_args = mock_twilio.messages.create.call_args
                assert 'to' in call_args.kwargs
                assert 'body' in call_args.kwargs
                assert test_answer in call_args.kwargs['body']

    def test_webhook_escalates_unknown_query(self, client, setup_customers):
        """Test webhook creates task when agent returns None (escalation)"""
        with patch('agent.main.twilio_client') as mock_twilio:
            with patch('agent.main.agent.answer_query') as mock_answer:
                with patch('agent.main.task_manager.create_task') as mock_task:
                    mock_answer.return_value = None  # Escalation triggered
                    mock_twilio.messages.create.return_value = Mock(sid="test-sid")
                    mock_task.return_value = {"id": "task-123"}

                    response = client.post('/webhook', data={
                        'From': 'whatsapp:+491234567890',
                        'Body': 'Ich benötige persönliche Beratung'
                    })

                    assert response.status_code == 200
                    # Verify task was created
                    mock_task.assert_called_once()
                    # Verify escalation message was sent
                    call_args = mock_twilio.messages.create.call_args
                    assert 'Vielen Dank für deine Frage' in call_args.kwargs['body']

    def test_webhook_sends_response_to_twilio(self, client, setup_customers):
        """Test webhook sends response back via Twilio WhatsApp"""
        # Ensure config is set correctly for this test
        from agent.main import config
        original_from = config.TWILIO_WHATSAPP_FROM
        config.TWILIO_WHATSAPP_FROM = 'whatsapp:+1234567890'

        try:
            with patch('agent.main.twilio_client') as mock_twilio:
                with patch('agent.main.agent.answer_query') as mock_answer:
                    mock_answer.return_value = "Test response"
                    mock_msg = Mock()
                    mock_msg.sid = "msg-123"
                    mock_twilio.messages.create.return_value = mock_msg

                    response = client.post('/webhook', data={
                        'From': 'whatsapp:+491234567890',
                        'Body': 'Test message'
                    })

                    assert response.status_code == 200
                    # Verify Twilio API was called correctly
                    mock_twilio.messages.create.assert_called_once()
                    call_kwargs = mock_twilio.messages.create.call_args.kwargs
                    assert call_kwargs['from_'] == 'whatsapp:+1234567890'
                    assert 'whatsapp:+' in call_kwargs['to']
                    assert 'Test response' in call_kwargs['body']
        finally:
            config.TWILIO_WHATSAPP_FROM = original_from


class TestAdminEndpoints:
    """Test admin task management and statistics endpoints"""

    @pytest.fixture
    def client(self):
        """Create test client for Flask app"""
        with patch('agent.main.twilio_client'):
            from agent.main import app
            app.config['TESTING'] = True
            return app.test_client()

    @pytest.fixture
    def setup_test_tasks(self):
        """Set up test tasks"""
        import json
        from pathlib import Path
        import uuid
        from datetime import datetime

        data_dir = Path(__file__).parent.parent / "data"
        data_dir.mkdir(exist_ok=True)

        tasks_file = data_dir / "tasks.json"
        task1_id = str(uuid.uuid4())
        task2_id = str(uuid.uuid4())

        # Backup existing file if it exists
        backup_file = None
        if tasks_file.exists():
            backup_file = data_dir / "tasks.json.bak"
            tasks_file.rename(backup_file)

        tasks_data = {
            "tasks": [
                {
                    "id": task1_id,
                    "task_type": "escalation",
                    "customer_name": "Max Mustermann",
                    "customer_phone": "+491234567890",
                    "query": "Persönliche Beratung gewünscht",
                    "status": "open",
                    "priority": "high",
                    "notes": "",
                    "created_date": datetime.now().isoformat(),
                    "updated_date": datetime.now().isoformat()
                },
                {
                    "id": task2_id,
                    "task_type": "escalation",
                    "customer_name": "Erika Musterfrau",
                    "customer_phone": "+491234567891",
                    "query": "Besuch angefordert",
                    "status": "closed",
                    "priority": "normal",
                    "notes": "Resolved by agent",
                    "created_date": datetime.now().isoformat(),
                    "updated_date": datetime.now().isoformat()
                }
            ]
        }

        with open(tasks_file, 'w', encoding='utf-8') as f:
            json.dump(tasks_data, f)

        # Reload the task_manager to get the new tasks
        from agent.main import task_manager
        task_manager.tasks = task_manager._load_tasks()

        yield task1_id, task2_id

        # Cleanup - restore backup or delete test file
        if tasks_file.exists():
            tasks_file.unlink()
        if backup_file and backup_file.exists():
            backup_file.rename(tasks_file)

    def test_admin_get_tasks(self, client, setup_test_tasks):
        """Test GET /tasks returns list of open tasks"""
        task1_id, _ = setup_test_tasks

        response = client.get('/tasks')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'tasks' in data
        assert isinstance(data['tasks'], list)
        # Should have at least the open task
        open_tasks = [t for t in data['tasks'] if t['status'] == 'open']
        assert len(open_tasks) >= 1

    def test_admin_update_task(self, client, setup_test_tasks):
        """Test PUT /tasks/<id> updates task status"""
        task1_id, _ = setup_test_tasks

        response = client.put(f'/tasks/{task1_id}', json={
            'status': 'closed',
            'notes': 'Completed by support team'
        })

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'closed'
        assert 'Completed by support team' in data['notes']

    def test_admin_get_stats(self, client, setup_test_tasks):
        """Test GET /stats returns system statistics"""
        response = client.get('/stats')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'total_tasks' in data
        assert 'open_tasks' in data
        assert 'closed_tasks' in data
        assert 'kb_documents' in data
        assert 'bestandskunden' in data
        assert isinstance(data['total_tasks'], int)
        assert isinstance(data['open_tasks'], int)
