"""
Tecis WhatsApp Agent - Flask Webhook Server

Handles incoming WhatsApp messages via Twilio, routes to Claude agent for KB lookups,
manages escalations, and provides admin endpoints for task management.
"""

import logging
import os
from datetime import datetime
from typing import Optional, Tuple

from flask import Flask, request, jsonify
from twilio.rest import Client

from agent.config import config
from agent.knowledge_base import KnowledgeBase
from agent.claude_agent import ClaudeRAGAgent
from agent.customer_filter import CustomerFilter
from agent.task_manager import TaskManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Initialize modules at module level
try:
    kb = KnowledgeBase(kb_path=config.KB_PATH)
    logger.info(f"Knowledge Base initialized from {config.KB_PATH}")
except Exception as e:
    logger.error(f"Failed to initialize Knowledge Base: {e}")
    raise

try:
    agent = ClaudeRAGAgent(knowledge_base=kb, api_key=config.CLAUDE_API_KEY)
    logger.info("Claude RAG Agent initialized")
except Exception as e:
    logger.error(f"Failed to initialize Claude RAG Agent: {e}")
    raise

try:
    customer_filter = CustomerFilter(whitelist_file=config.CUSTOMER_WHITELIST_FILE)
    logger.info(f"Customer Filter initialized with {len(customer_filter.list_bestandskunden())} customers")
except Exception as e:
    logger.error(f"Failed to initialize Customer Filter: {e}")
    raise

try:
    task_manager = TaskManager(tasks_file=config.TASK_FILE_PATH)
    logger.info(f"Task Manager initialized")
except Exception as e:
    logger.error(f"Failed to initialize Task Manager: {e}")
    raise

try:
    twilio_client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
    logger.info("Twilio Client initialized")
except Exception as e:
    logger.warning(f"Failed to initialize Twilio Client: {e}")
    # Create a mock client that will fail gracefully if used
    twilio_client = None


def extract_phone_from_whatsapp(whatsapp_from: str) -> str:
    """
    Extract phone number from Twilio WhatsApp format.

    Converts "whatsapp:+491234567890" to "+491234567890"

    Args:
        whatsapp_from: Twilio WhatsApp format phone number

    Returns:
        Normalized phone number with leading +
    """
    if whatsapp_from.startswith("whatsapp:"):
        return whatsapp_from.replace("whatsapp:", "")
    return whatsapp_from


def send_whatsapp_message(to_phone: str, message_text: str) -> bool:
    """
    Send a WhatsApp message via Twilio.

    Args:
        to_phone: Phone number to send to (with or without +)
        message_text: Message text to send

    Returns:
        True if successful, False otherwise
    """
    try:
        # Check if twilio_client is available
        if twilio_client is None:
            logger.warning(f"Twilio client not initialized. Message not sent to {to_phone}")
            return False

        # Ensure phone number has proper format
        if not to_phone.startswith("+"):
            to_phone = "+" + to_phone

        # Format for Twilio WhatsApp
        whatsapp_to = f"whatsapp:{to_phone}"

        message = twilio_client.messages.create(
            from_=config.TWILIO_WHATSAPP_FROM,
            to=whatsapp_to,
            body=message_text
        )

        logger.info(f"WhatsApp message sent to {whatsapp_to} (SID: {message.sid})")
        return True
    except Exception as e:
        logger.error(f"Failed to send WhatsApp message to {to_phone}: {e}")
        return False


@app.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint.

    Returns system status and statistics.
    """
    try:
        kb_docs = len(kb.load_all_documents())
        bestandskunden_count = len(customer_filter.list_bestandskunden())
        task_stats = task_manager.get_statistics()
        open_tasks = task_stats.get('open_tasks', 0)

        return jsonify({
            'status': 'ok',
            'kb_documents': kb_docs,
            'bestandskunden': bestandskunden_count,
            'open_tasks': open_tasks
        }), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


@app.route('/webhook', methods=['POST'])
def webhook():
    """
    Twilio WhatsApp webhook handler.

    Processes incoming WhatsApp messages from customers.

    Flow:
    1. Extract From (WhatsApp number) and Body (message text)
    2. Verify customer is Bestandskunde
    3. Route to Claude agent for KB lookup
    4. If answer found: send response and return 200
    5. If escalation (answer is None): create task, send escalation message, return 200
    """
    try:
        # Extract message data from Twilio webhook
        whatsapp_from = request.form.get('From', '')
        message_body = request.form.get('Body', '').strip()

        if not whatsapp_from or not message_body:
            logger.warning("Received webhook with missing From or Body")
            return jsonify({'error': 'Missing From or Body'}), 400

        # Extract phone number from WhatsApp format
        phone = extract_phone_from_whatsapp(whatsapp_from)
        logger.info(f"Received message from {phone}: {message_body}")

        # Verify customer is Bestandskunde
        if not customer_filter.is_bestandskunde(phone):
            logger.warning(f"Rejected message from unknown customer: {phone}")
            return jsonify({'error': 'Unknown customer'}), 403

        # Get customer name
        customer_name = customer_filter.get_customer_name(phone)
        logger.info(f"Message from known customer: {customer_name}")

        # Try to answer using agent
        answer = agent.answer_query(message_body, customer_id=phone)

        if answer is not None:
            # Answer found in KB - send response
            logger.info(f"Found answer for query from {customer_name}")
            success = send_whatsapp_message(phone, answer)
            return jsonify({'status': 'answered', 'success': success}), 200
        else:
            # Escalation needed - create task and send message
            logger.info(f"Escalating query from {customer_name} to task system")

            # Create escalation task
            task = task_manager.create_task(
                task_type='escalation',
                customer_name=customer_name,
                customer_phone=phone,
                query=message_body,
                status='open',
                priority='high',
                notes=f"Message received: {message_body}"
            )
            logger.info(f"Created task {task['id']} for customer {customer_name}")

            # Send escalation message to customer
            escalation_message = (
                "Vielen Dank für deine Frage! "
                "Wir konnten keine passende Antwort finden. "
                "Unser Team wird sich in 2-4 Werktagen bei dir melden."
            )
            success = send_whatsapp_message(phone, escalation_message)

            return jsonify({
                'status': 'escalated',
                'task_id': task['id'],
                'success': success
            }), 200

    except Exception as e:
        logger.error(f"Error processing webhook: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.route('/tasks', methods=['GET'])
def get_tasks():
    """
    Admin endpoint to list all tasks.

    Returns:
        JSON list of all tasks
    """
    try:
        tasks = task_manager.get_tasks()
        return jsonify({'tasks': tasks}), 200
    except Exception as e:
        logger.error(f"Error retrieving tasks: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/tasks/<task_id>', methods=['PUT'])
def update_task(task_id: str):
    """
    Admin endpoint to update a task.

    Args:
        task_id: ID of the task to update

    Request body (JSON):
        - status: (optional) New task status
        - priority: (optional) New priority level
        - notes: (optional) New notes

    Returns:
        Updated task data
    """
    try:
        data = request.get_json() or {}

        # Update task with provided fields
        task = task_manager.update_task(
            task_id,
            status=data.get('status'),
            priority=data.get('priority'),
            notes=data.get('notes')
        )

        logger.info(f"Updated task {task_id}")
        return jsonify(task), 200
    except ValueError as e:
        logger.warning(f"Task not found: {task_id}")
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        logger.error(f"Error updating task: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/stats', methods=['GET'])
def get_stats():
    """
    Admin endpoint to get system statistics.

    Returns:
        JSON with task stats, KB documents count, and customer count
    """
    try:
        # Get task statistics
        task_stats = task_manager.get_statistics()

        # Get KB and customer counts
        kb_docs = len(kb.load_all_documents())
        bestandskunden_count = len(customer_filter.list_bestandskunden())

        return jsonify({
            'total_tasks': task_stats['total_tasks'],
            'open_tasks': task_stats['open_tasks'],
            'closed_tasks': task_stats['closed_tasks'],
            'kb_documents': kb_docs,
            'bestandskunden': bestandskunden_count,
            'timestamp': datetime.now().isoformat()
        }), 200
    except Exception as e:
        logger.error(f"Error retrieving stats: {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    # Run Flask app
    port = config.FLASK_PORT
    debug = config.DEBUG
    logger.info(f"Starting Flask app on port {port} (debug={debug})")
    app.run(host='0.0.0.0', port=port, debug=debug)
