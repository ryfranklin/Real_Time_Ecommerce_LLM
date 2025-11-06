"""Tests for AI agents with mocked LLM calls."""

from unittest.mock import Mock, patch
from uuid import uuid4

import pytest

from agents.agent_customer_behavior import BehaviorNarrative, CustomerBehaviorAgent, CustomerPersona
from agents.agent_enrichment import EnrichmentAgent, IntentClassification, SentimentAnalysis
from schemas.models import IntentType, SentimentType


class TestCustomerBehaviorAgent:
    """Test CustomerBehaviorAgent with mocked LLM."""

    @pytest.fixture
    def mock_llm(self):
        """Create a mock LLM."""
        mock = Mock()
        mock_response = Mock()
        mock_response.content = '{"persona_name": "Test Persona", "shopping_style": "researcher"}'
        mock.invoke.return_value = mock_response
        return mock

    def test_generate_persona(self, mock_llm):
        """Test persona generation."""
        with patch("agents.agent_customer_behavior.ChatOpenAI") as mock_chat:
            mock_chat.return_value = mock_llm
            agent = CustomerBehaviorAgent()

            persona = agent.generate_persona(customer_age=30, customer_gender="Male")
            assert isinstance(persona, CustomerPersona)
            assert persona.persona_name
            assert persona.shopping_style

    def test_generate_behavior_narrative(self, mock_llm):
        """Test behavior narrative generation."""
        with patch("agents.agent_customer_behavior.ChatOpenAI") as mock_chat:
            mock_chat.return_value = mock_llm
            agent = CustomerBehaviorAgent()

            persona = CustomerPersona(
                persona_name="Test",
                shopping_style="researcher",
                browsing_pattern="Browses products",
                purchase_frequency="weekly",
                typical_session_duration=600,
            )

            narrative = agent.generate_behavior_narrative(persona)
            assert isinstance(narrative, BehaviorNarrative)
            assert narrative.session_flow
            assert narrative.motivation

    def test_create_session_from_narrative(self):
        """Test session creation from narrative."""
        agent = CustomerBehaviorAgent()
        narrative = BehaviorNarrative(
            session_flow=["view_homepage", "search_for_product", "view_product"],
            motivation="Looking for a product",
            outcome="purchase",
        )

        session = agent.create_session_from_narrative(narrative, customer_id=uuid4())
        assert session.session_id is not None
        assert len(session.events) > 0
        assert session.started_at is not None


class TestEnrichmentAgent:
    """Test EnrichmentAgent with mocked LLM."""

    @pytest.fixture
    def mock_llm(self):
        """Create a mock LLM."""
        mock = Mock()
        mock_response = Mock()
        mock_response.content = '{"sentiment": "positive", "score": 0.8, "confidence": 0.9}'
        mock.invoke.return_value = mock_response
        return mock

    def test_generate_summary(self, mock_llm):
        """Test summary generation."""
        with patch("agents.agent_enrichment.ChatOpenAI") as mock_chat:
            mock_chat.return_value = mock_llm
            agent = EnrichmentAgent()

            summary = agent.generate_summary("This is a test product description.")
            assert isinstance(summary, str)
            assert len(summary) > 0

    def test_analyze_sentiment(self, mock_llm):
        """Test sentiment analysis."""
        with patch("agents.agent_enrichment.ChatOpenAI") as mock_chat:
            mock_chat.return_value = mock_llm
            agent = EnrichmentAgent()

            sentiment = agent.analyze_sentiment("I love this product!")
            assert isinstance(sentiment, SentimentAnalysis)
            assert sentiment.sentiment in [
                SentimentType.POSITIVE,
                SentimentType.NEGATIVE,
                SentimentType.NEUTRAL,
            ]
            assert -1 <= sentiment.score <= 1

    def test_classify_intent(self, mock_llm):
        """Test intent classification."""
        mock_response = Mock()
        mock_response.content = '{"intent": "purchase", "confidence": 0.85}'
        mock_llm = Mock()
        mock_llm.invoke.return_value = mock_response

        with patch("agents.agent_enrichment.ChatOpenAI") as mock_chat:
            mock_chat.return_value = mock_llm
            agent = EnrichmentAgent()

            intent = agent.classify_intent("I want to buy this product")
            assert isinstance(intent, IntentClassification)
            assert intent.intent in [
                IntentType.PURCHASE,
                IntentType.BROWSING,
                IntentType.SUPPORT,
                IntentType.COMPARISON,
                IntentType.ABANDONMENT,
            ]
            assert 0 <= intent.confidence <= 1

    def test_extract_keywords(self, mock_llm):
        """Test keyword extraction."""
        mock_response = Mock()
        mock_response.content = "wireless, headphones, noise cancellation, premium, audio"
        mock_llm = Mock()
        mock_llm.invoke.return_value = mock_response

        with patch("agents.agent_enrichment.ChatOpenAI") as mock_chat:
            mock_chat.return_value = mock_llm
            agent = EnrichmentAgent()

            keywords = agent.extract_keywords("Premium wireless headphones with noise cancellation")
            assert isinstance(keywords, list)
            assert len(keywords) > 0

    def test_enrich_entity(self, mock_llm):
        """Test entity enrichment."""
        with patch("agents.agent_enrichment.ChatOpenAI") as mock_chat:
            mock_chat.return_value = mock_llm
            agent = EnrichmentAgent()

            entity_id = uuid4()
            enrichment = agent.enrich_entity("product", entity_id, "Test product description")

            assert enrichment.entity_type == "product"
            assert enrichment.entity_id == entity_id
            assert enrichment.summary is not None
