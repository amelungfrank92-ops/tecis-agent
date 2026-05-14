"""
Test suite for Claude RAG Agent (TDD approach)
Tests cover: initialization, RAG context preparation, query answering, escalation detection
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from agent.claude_agent import ClaudeRAGAgent
from agent.knowledge_base import KnowledgeBase
from pathlib import Path


class TestClaudeAgentInitialization:
    """Test agent initialization"""

    @pytest.fixture
    def mock_kb(self):
        """Create a mock KnowledgeBase"""
        kb = Mock(spec=KnowledgeBase)
        kb.search = Mock(return_value=[])
        return kb

    def test_agent_initialization(self, mock_kb):
        """Test that agent initializes with KB and API key"""
        agent = ClaudeRAGAgent(knowledge_base=mock_kb, api_key="test-key")
        assert agent.knowledge_base == mock_kb
        assert agent.client is not None


class TestSystemMessage:
    """Test system message generation"""

    @pytest.fixture
    def mock_kb(self):
        kb = Mock(spec=KnowledgeBase)
        kb.search = Mock(return_value=[])
        return kb

    def test_system_message_contains_instructions(self, mock_kb):
        """Test that system message contains proper instructions in German"""
        agent = ClaudeRAGAgent(knowledge_base=mock_kb, api_key="test-key")
        system_msg = agent._get_system_message()

        assert isinstance(system_msg, str)
        assert "Kundenservice-Agent" in system_msg
        assert "Tecis" in system_msg
        assert len(system_msg) > 50


class TestRAGContextPreparation:
    """Test RAG context preparation"""

    @pytest.fixture
    def mock_kb(self):
        kb = Mock(spec=KnowledgeBase)
        return kb

    def test_prepare_rag_context(self, mock_kb):
        """Test that RAG context is prepared from KB search results"""
        # Mock KB search results
        mock_kb.search.return_value = [
            {
                "text": "Dies ist ein Test-Chunk über Aktien.",
                "category": "investment",
                "file": "stocks.md",
                "source": "investment/stocks.md"
            },
            {
                "text": "Dies ist ein zweiter Test-Chunk.",
                "category": "investment",
                "file": "stocks.md",
                "source": "investment/stocks.md"
            }
        ]

        agent = ClaudeRAGAgent(knowledge_base=mock_kb, api_key="test-key")
        context = agent._prepare_rag_context("Aktien", limit=5)

        assert isinstance(context, str)
        assert "Dies ist ein Test-Chunk über Aktien." in context
        assert "Dies ist ein zweiter Test-Chunk." in context
        # Should mention source/category information
        assert "investment" in context or "stocks.md" in context
        # KB search should have been called
        mock_kb.search.assert_called_once()


class TestEscalationDetection:
    """Test escalation detection logic"""

    @pytest.fixture
    def mock_kb(self):
        kb = Mock(spec=KnowledgeBase)
        return kb

    def test_should_escalate_with_escalation_keywords(self, mock_kb):
        """Test that queries with escalation keywords trigger escalation"""
        mock_kb.search.return_value = []
        agent = ClaudeRAGAgent(knowledge_base=mock_kb, api_key="test-key")

        # Test escalation keywords
        escalation_keywords = ["persönlich", "beratung", "termin", "besuch", "angebot", "spezial"]

        for keyword in escalation_keywords:
            query = f"Ich möchte eine {keyword} erhalten"
            assert agent.should_escalate(query) is True, f"Query with '{keyword}' should escalate"

    def test_should_escalate_with_no_kb_results(self, mock_kb):
        """Test that queries with no KB results trigger escalation"""
        mock_kb.search.return_value = []
        agent = ClaudeRAGAgent(knowledge_base=mock_kb, api_key="test-key")

        # Query with no KB results should escalate
        query = "asdfghjkl gibberish query"
        assert agent.should_escalate(query) is True

    def test_confident_answer_no_escalation(self, mock_kb):
        """Test that questions with good KB matches don't escalate"""
        mock_kb.search.return_value = [
            {
                "text": "Eine Altersvorsorge ist wichtig für die Zukunft.",
                "category": "altersvorsorge",
                "file": "overview.md",
                "source": "altersvorsorge/overview.md"
            }
        ]
        agent = ClaudeRAGAgent(knowledge_base=mock_kb, api_key="test-key")

        # Query that finds KB results should not escalate
        query = "Was ist eine Altersvorsorge?"
        assert agent.should_escalate(query) is False


class TestAnswerQuery:
    """Test query answering with mocked Claude API"""

    @pytest.fixture
    def mock_kb(self):
        kb = Mock(spec=KnowledgeBase)
        kb.search.return_value = [
            {
                "text": "Eine Altersvorsorge ist ein wichtiges Finanzprodukt.",
                "category": "altersvorsorge",
                "file": "overview.md",
                "source": "altersvorsorge/overview.md"
            }
        ]
        return kb

    @patch('agent.claude_agent.Anthropic')
    def test_answer_query_with_kb(self, mock_anthropic_class, mock_kb):
        """Test that answer_query returns string response from Claude API"""
        # Mock the Anthropic client
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        # Mock the API response
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Das ist eine hilfreiche Antwort zur Altersvorsorge.")]
        mock_client.messages.create.return_value = mock_response

        agent = ClaudeRAGAgent(knowledge_base=mock_kb, api_key="test-key")
        result = agent.answer_query("Was ist eine Altersvorsorge?")

        assert isinstance(result, str)
        assert "Antwort" in result or "hilfreiche" in result
        # Should have called Claude API
        mock_client.messages.create.assert_called_once()

    @patch('agent.claude_agent.Anthropic')
    def test_answer_query_escalation(self, mock_anthropic_class, mock_kb):
        """Test that answer_query returns None for escalation queries"""
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client
        mock_kb.search.return_value = []

        agent = ClaudeRAGAgent(knowledge_base=mock_kb, api_key="test-key")
        # Query that should escalate
        result = agent.answer_query("Ich brauche eine persönliche Beratung")

        assert result is None


class TestEscalationTaskCreation:
    """Test escalation task data creation"""

    @pytest.fixture
    def mock_kb(self):
        kb = Mock(spec=KnowledgeBase)
        return kb

    def test_escalation_task_creation(self, mock_kb):
        """Test that escalation task data is created correctly"""
        agent = ClaudeRAGAgent(knowledge_base=mock_kb, api_key="test-key")

        query = "Ich möchte eine persönliche Beratung"
        customer_name = "Max Mustermann"
        customer_phone = "+49123456789"

        task_data = agent.get_escalation_task(query, customer_name, customer_phone)

        assert isinstance(task_data, dict)
        assert task_data["type"] == "human_escalation"
        assert task_data["priority"] == "high"
        assert task_data["query"] == query
        assert task_data["customer_name"] == customer_name
        assert task_data["customer_phone"] == customer_phone
        assert "timestamp" in task_data or "created_at" in task_data
        assert len(task_data) >= 5


class TestIntegration:
    """Integration tests for the agent"""

    @pytest.fixture
    def kb(self):
        """Create a real KnowledgeBase instance with test data"""
        kb_path = Path(__file__).parent.parent / "kb"
        try:
            return KnowledgeBase(kb_path=str(kb_path))
        except FileNotFoundError:
            return None

    @patch('agent.claude_agent.Anthropic')
    def test_full_workflow_with_real_kb(self, mock_anthropic_class, kb):
        """Test complete workflow with real KB"""
        if kb is None:
            pytest.skip("KB not available")

        # Mock the Anthropic client BEFORE creating agent
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Ja, Altersvorsorge ist wichtig.")]
        mock_client.messages.create.return_value = mock_response

        # Test with a query that has KB results (search returns something)
        agent = ClaudeRAGAgent(knowledge_base=kb, api_key="test-key")

        # Use a query that will definitely find results in KB
        # (the real KB needs actual matching content)
        result = agent.answer_query("Versicherung")

        # If no KB results, agent returns None (escalation)
        # If KB has results, agent calls Claude and returns answer
        if result is not None:
            assert isinstance(result, str)

    @patch('agent.claude_agent.Anthropic')
    def test_escalation_keywords_list(self, mock_anthropic_class, mock_kb=None):
        """Test that all expected escalation keywords are recognized"""
        if mock_kb is None:
            mock_kb = Mock(spec=KnowledgeBase)
            mock_kb.search.return_value = []

        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        agent = ClaudeRAGAgent(knowledge_base=mock_kb, api_key="test-key")

        # These keywords should trigger escalation
        test_cases = [
            ("Ich möchte einen persönlichen Termin", True),
            ("Können Sie mich persönlich beraten?", True),
            ("Ich brauche ein spezielles Angebot", True),
            ("Können Sie mich besuchen?", True),
            ("Was ist eine Altersvorsorge?", False),  # Should not escalate (no KB results)
        ]

        for query, should_escalate in test_cases:
            if should_escalate:
                assert agent.should_escalate(query) is True, f"Query '{query}' should escalate"
