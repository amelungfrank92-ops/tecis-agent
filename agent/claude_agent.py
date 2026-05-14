"""
Claude RAG Agent for Tecis WhatsApp Customer Service

Handles:
- RAG context preparation from Knowledge Base
- Query answering using Claude API with RAG context
- Escalation detection for out-of-scope queries
- Escalation task creation for human handoff
"""

import os
from datetime import datetime
from typing import Optional, List, Dict
from anthropic import Anthropic

from agent.knowledge_base import KnowledgeBase


class ClaudeRAGAgent:
    """
    Claude-powered RAG agent for customer service.

    Features:
    - Searches knowledge base for relevant context
    - Sends queries to Claude with RAG context
    - Detects when queries need human escalation
    - Creates escalation tasks with customer info
    """

    # Escalation keywords that trigger human handoff
    ESCALATION_KEYWORDS = [
        "persönlich",
        "beratung",
        "termin",
        "besuch",
        "angebot",
        "spezial"
    ]

    def __init__(self, knowledge_base: KnowledgeBase, api_key: Optional[str] = None):
        """
        Initialize the Claude RAG Agent.

        Args:
            knowledge_base: KnowledgeBase instance for RAG context
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
        """
        self.knowledge_base = knowledge_base
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.client = Anthropic(api_key=self.api_key)

    def _get_system_message(self) -> str:
        """
        Generate system message for Claude.

        Returns:
            System prompt in German for customer service agent
        """
        return (
            "Du bist ein hilfreicher Kundenservice-Agent für Tecis Finanzvertrieb. "
            "Deine Aufgabe ist es, Kundenfragen zu Versicherungsprodukten, "
            "Altersvorsorge und Finanzdienstleistungen zu beantworten. "
            "Nutze die bereitgestellten Informationen aus der Wissensdatenbank. "
            "Sei freundlich, professionell und informativ. "
            "Antworte auf Deutsch."
        )

    def _prepare_rag_context(self, query: str, limit: int = 5) -> str:
        """
        Prepare RAG context from knowledge base search results.

        Args:
            query: Customer query to search for
            limit: Maximum number of KB chunks to include

        Returns:
            Formatted string with RAG context for Claude
        """
        # Search knowledge base for relevant chunks
        search_results = self.knowledge_base.search(query, limit=limit)

        if not search_results:
            return "Keine relevanten Informationen in der Wissensdatenbank gefunden."

        # Format results with metadata
        context_lines = ["Relevante Informationen aus der Wissensdatenbank:"]

        for i, result in enumerate(search_results, 1):
            context_lines.append(f"\n[{i}] Quelle: {result['source']} (Kategorie: {result['category']})")
            context_lines.append(f"Inhalt: {result['text']}")

        return "\n".join(context_lines)

    def should_escalate(self, query: str) -> bool:
        """
        Determine if a query should be escalated to a human agent.

        Escalates if:
        - Query contains escalation keywords (persönlich, beratung, termin, etc.)
        - No relevant KB results found

        Args:
            query: Customer query to evaluate

        Returns:
            True if query should be escalated, False otherwise
        """
        query_lower = query.lower()

        # Check for escalation keywords
        for keyword in self.ESCALATION_KEYWORDS:
            if keyword in query_lower:
                return True

        # Check if KB has relevant results
        search_results = self.knowledge_base.search(query, limit=3)

        if not search_results:
            return True

        return False

    def answer_query(self, query: str, customer_id: Optional[str] = None) -> Optional[str]:
        """
        Answer a customer query using RAG-enhanced Claude API.

        Returns None if query should be escalated instead of answered.

        Args:
            query: Customer query to answer
            customer_id: Optional customer ID for tracking

        Returns:
            String answer from Claude, or None if escalation needed
        """
        # Check if query should be escalated
        if self.should_escalate(query):
            return None

        # Prepare RAG context
        rag_context = self._prepare_rag_context(query, limit=5)

        # Build prompt with RAG context
        system_message = self._get_system_message()
        user_prompt = (
            f"Wissensdatenbank-Kontext:\n{rag_context}\n\n"
            f"Kundenfrage: {query}\n\n"
            "Bitte antworte auf Basis der verfügbaren Informationen."
        )

        # Call Claude API
        response = self.client.messages.create(
            model="claude-opus-4-7",
            max_tokens=500,
            system=system_message,
            messages=[
                {"role": "user", "content": user_prompt}
            ]
        )

        # Extract and return response text
        return response.content[0].text

    def get_escalation_task(
        self,
        query: str,
        customer_name: str,
        customer_phone: str
    ) -> Dict:
        """
        Create an escalation task for human agent handoff.

        Args:
            query: Original customer query
            customer_name: Customer's name
            customer_phone: Customer's phone number

        Returns:
            Dictionary with escalation task data
        """
        return {
            "type": "human_escalation",
            "priority": "high",
            "query": query,
            "customer_name": customer_name,
            "customer_phone": customer_phone,
            "timestamp": datetime.now().isoformat(),
            "escalation_reason": "Query requires human assistance or meets escalation criteria"
        }
