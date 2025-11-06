"""Enrichment agent using GPT-4o for summarization, sentiment analysis, and intent classification."""

import json
import logging
from decimal import Decimal
from pathlib import Path
from uuid import UUID

from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from config import settings
from schemas.models import Enrichment, IntentType, SentimentType

logging.basicConfig(level=getattr(logging, settings.log_level))
logger = logging.getLogger(__name__)


class SentimentAnalysis(BaseModel):
    """Sentiment analysis result."""

    sentiment: SentimentType = Field(..., description="Sentiment classification")
    score: float = Field(..., ge=-1, le=1, description="Sentiment score from -1 to 1")
    confidence: float = Field(..., ge=0, le=1, description="Confidence score from 0 to 1")


class IntentClassification(BaseModel):
    """Intent classification result."""

    intent: IntentType = Field(..., description="Intent classification")
    confidence: float = Field(..., ge=0, le=1, description="Confidence score from 0 to 1")


class EnrichmentResult(BaseModel):
    """Complete enrichment result."""

    summary: str = Field(..., description="Generated summary")
    sentiment: SentimentAnalysis = Field(..., description="Sentiment analysis")
    intent: IntentClassification = Field(..., description="Intent classification")
    keywords: list[str] = Field(default_factory=list, description="Extracted keywords")


class EnrichmentAgent:
    """Agent for enriching e-commerce data with LLM-generated insights."""

    def __init__(self):
        """Initialize the enrichment agent."""
        if not settings.openai_api_key:
            raise ValueError("OpenAI API key is required for enrichment agent")
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=0.3,  # Lower temperature for more consistent analysis
            api_key=settings.openai_api_key,
        )

    def generate_summary(self, text: str, entity_type: str = "product") -> str:
        """Generate a concise summary of the text."""
        try:
            prompt = f"""Summarize the following {entity_type} information in 2-3 sentences:
{text}

Provide a clear, concise summary highlighting key points."""
            response = self.llm.invoke(prompt)
            content = response.content
            return content.strip() if content else ""
        except Exception as e:
            logger.error(f"Failed to generate summary: {e}")
            return f"Summary unavailable: {str(e)}"

    def analyze_sentiment(self, text: str) -> SentimentAnalysis:
        """Analyze sentiment of the text."""
        try:
            prompt = f"""Analyze the sentiment of this text and provide:
1. Sentiment classification: positive, negative, or neutral
2. Sentiment score: -1.0 (very negative) to 1.0 (very positive)
3. Confidence: 0.0 to 1.0

Text: {text}

Respond in JSON format: {{"sentiment": "positive/negative/neutral", "score": 0.0, "confidence": 0.0}}"""
            response = self.llm.invoke(prompt)
            content = response.content.strip()

            # Parse JSON response
            # In production, use Instructor for structured output
            try:
                result = json.loads(content)
                sentiment_str = result.get("sentiment", "neutral").lower()
                sentiment = SentimentType.NEUTRAL
                if "positive" in sentiment_str:
                    sentiment = SentimentType.POSITIVE
                elif "negative" in sentiment_str:
                    sentiment = SentimentType.NEGATIVE

                return SentimentAnalysis(
                    sentiment=sentiment,
                    score=float(result.get("score", 0.0)),
                    confidence=float(result.get("confidence", 0.5)),
                )
            except json.JSONDecodeError:
                logger.warning("Failed to parse sentiment JSON, using defaults")
                return SentimentAnalysis(sentiment=SentimentType.NEUTRAL, score=0.0, confidence=0.5)
        except Exception as e:
            logger.error(f"Failed to analyze sentiment: {e}")
            return SentimentAnalysis(sentiment=SentimentType.NEUTRAL, score=0.0, confidence=0.0)

    def classify_intent(self, text: str, context: str = "") -> IntentClassification:
        """Classify the intent of the text."""
        try:
            prompt = f"""Classify the intent of this e-commerce interaction:
Text: {text}
Context: {context}

Classify as one of: purchase, browsing, support, comparison, abandonment

Respond in JSON format: {{"intent": "purchase/browsing/support/comparison/abandonment", "confidence": 0.0}}"""
            response = self.llm.invoke(prompt)
            content = response.content.strip()

            try:
                result = json.loads(content)
                intent_str = result.get("intent", "browsing").lower()
                intent = IntentType.BROWSING
                if "purchase" in intent_str:
                    intent = IntentType.PURCHASE
                elif "support" in intent_str:
                    intent = IntentType.SUPPORT
                elif "comparison" in intent_str:
                    intent = IntentType.COMPARISON
                elif "abandonment" in intent_str:
                    intent = IntentType.ABANDONMENT

                return IntentClassification(
                    intent=intent, confidence=float(result.get("confidence", 0.5))
                )
            except json.JSONDecodeError:
                logger.warning("Failed to parse intent JSON, using defaults")
                return IntentClassification(intent=IntentType.BROWSING, confidence=0.5)
        except Exception as e:
            logger.error(f"Failed to classify intent: {e}")
            return IntentClassification(intent=IntentType.BROWSING, confidence=0.0)

    def extract_keywords(self, text: str, max_keywords: int = 5) -> list[str]:
        """Extract key terms from the text."""
        try:
            prompt = f"""Extract {max_keywords} key terms or keywords from this text:
{text}

Return as a comma-separated list of keywords."""
            response = self.llm.invoke(prompt)
            keywords = [k.strip() for k in response.content.strip().split(",")]
            return keywords[:max_keywords]
        except Exception as e:
            logger.error(f"Failed to extract keywords: {e}")
            return []

    def enrich_entity(
        self, entity_type: str, entity_id: UUID, text: str, context: str = ""
    ) -> Enrichment:
        """Enrich an entity with summary, sentiment, intent, and keywords."""
        logger.info(f"Enriching {entity_type} entity {entity_id}")

        # Generate summary
        summary = self.generate_summary(text, entity_type)

        # Analyze sentiment
        sentiment_analysis = self.analyze_sentiment(text)

        # Classify intent
        intent_classification = self.classify_intent(text, context)

        # Extract keywords
        keywords = self.extract_keywords(text)

        enrichment = Enrichment(
            entity_type=entity_type,
            entity_id=entity_id,
            summary=summary,
            sentiment=sentiment_analysis.sentiment,
            sentiment_score=Decimal(str(sentiment_analysis.score)),
            intent=intent_classification.intent,
            intent_confidence=Decimal(str(intent_classification.confidence)),
            keywords=keywords,
        )

        return enrichment

    def enrich_product(self, product_id: UUID, description: str, name: str = "") -> Enrichment:
        """Enrich a product with LLM-generated insights."""
        text = f"{name}: {description}" if name else description
        return self.enrich_entity("product", product_id, text, context="product catalog")

    def enrich_customer_review(
        self, review_id: UUID, review_text: str, product_name: str = ""
    ) -> Enrichment:
        """Enrich a customer review."""
        context = f"Review for product: {product_name}" if product_name else ""
        return self.enrich_entity("review", review_id, review_text, context=context)

    def enrich_session(self, session_id: UUID, session_data: dict) -> Enrichment:
        """Enrich a customer session."""
        # Create text representation of session
        events_summary = f"Session with {len(session_data.get('events', []))} events"
        context = f"Customer session activity: {events_summary}"
        text = json.dumps(session_data, default=str)
        return self.enrich_entity("session", session_id, text, context=context)

    def process_file(
        self, input_file: Path, output_file: Path, entity_type: str = "product"
    ) -> None:
        """Process a JSON file and enrich all entities."""
        logger.info(f"Processing {input_file} -> {output_file}")

        if not input_file.exists():
            logger.error(f"Input file not found: {input_file}")
            return

        # Load entities
        with open(input_file, encoding="utf-8") as f:
            entities = json.load(f)

        enriched_data = []
        for entity in entities:
            try:
                entity_id = UUID(
                    entity.get("product_id") or entity.get("customer_id") or entity.get("order_id")
                )
                text = entity.get("description") or entity.get("summary") or json.dumps(entity)

                enrichment = self.enrich_entity(entity_type, entity_id, text)
                enriched_data.append(enrichment.model_dump(mode="json"))
            except Exception as e:
                logger.warning(f"Failed to enrich entity: {e}")
                continue

        # Save enriched data
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(enriched_data, f, indent=2, default=str)

        logger.info(f"Enriched {len(enriched_data)} entities and saved to {output_file}")


def main():
    """Example usage of the enrichment agent."""
    if not settings.openai_api_key:
        logger.error("OpenAI API key is required")
        return

    agent = EnrichmentAgent()

    # Example: Enrich a product
    from uuid import uuid4

    product_id = uuid4()
    enrichment = agent.enrich_product(
        product_id,
        "High-quality wireless headphones with noise cancellation and 30-hour battery life",
        "Premium Wireless Headphones",
    )

    print(f"Enrichment ID: {enrichment.enrichment_id}")
    print(f"Summary: {enrichment.summary}")
    print(f"Sentiment: {enrichment.sentiment} (score: {enrichment.sentiment_score})")
    print(f"Intent: {enrichment.intent} (confidence: {enrichment.intent_confidence})")
    print(f"Keywords: {enrichment.keywords}")


if __name__ == "__main__":
    main()
