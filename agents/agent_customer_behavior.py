"""Customer behavior agent using LangChain and Instructor for persona simulation."""

import logging
from datetime import datetime, timedelta
from uuid import UUID

from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from config import settings
from schemas.models import EventType, Session, SessionEvent

logging.basicConfig(level=getattr(logging, settings.log_level))
logger = logging.getLogger(__name__)


class CustomerPersona(BaseModel):
    """Customer persona model for behavior simulation."""

    persona_name: str = Field(..., description="Name of the persona")
    shopping_style: str = Field(
        ..., description="Shopping style (e.g., 'impulse buyer', 'researcher', 'bargain hunter')"
    )
    browsing_pattern: str = Field(..., description="Typical browsing pattern description")
    purchase_frequency: str = Field(
        ..., description="Purchase frequency (e.g., 'daily', 'weekly', 'monthly')"
    )
    preferred_categories: list[str] = Field(
        default_factory=list, description="Preferred product categories"
    )
    typical_session_duration: int = Field(..., description="Typical session duration in seconds")


class BehaviorNarrative(BaseModel):
    """Generated behavior narrative for a session."""

    session_flow: list[str] = Field(..., description="Sequence of actions in the session")
    motivation: str = Field(..., description="Customer's motivation for the session")
    outcome: str = Field(
        ..., description="Session outcome (e.g., 'purchase', 'cart_abandonment', 'browsing')"
    )


class CustomerBehaviorAgent:
    """Agent for simulating realistic customer behavior patterns."""

    def __init__(self):
        """Initialize the customer behavior agent."""
        if not settings.openai_api_key:
            raise ValueError("OpenAI API key is required for customer behavior agent")
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=0.7,
            api_key=settings.openai_api_key,
        )

    def generate_persona(
        self, customer_age: int | None = None, customer_gender: str | None = None
    ) -> CustomerPersona:
        """Generate a customer persona using GPT-4o."""
        try:
            prompt = f"""Generate a realistic e-commerce customer persona.
Consider demographics: age={customer_age}, gender={customer_gender}

Create a persona with:
- A descriptive persona name
- Shopping style (e.g., 'impulse buyer', 'researcher', 'bargain hunter', 'loyal customer')
- Browsing pattern description
- Purchase frequency (daily, weekly, monthly, occasional)
- 2-3 preferred product categories
- Typical session duration in seconds (60-1800)

Return as structured data."""
            response = self.llm.invoke(prompt)
            # Parse the response into CustomerPersona
            # For simplicity, we'll use a structured approach
            # In production, you might use Instructor for better structured outputs
            content = response.content
            # Parse JSON-like content from LLM response
            # This is a simplified parser - in production use Instructor
            logger.debug(f"Generated persona: {content}")
            # For now, return a default persona structure
            # In a full implementation, you'd parse the LLM response properly
            return CustomerPersona(
                persona_name="Default Persona",
                shopping_style="casual browser",
                browsing_pattern="Browses multiple categories, compares products",
                purchase_frequency="weekly",
                preferred_categories=["electronics", "clothing"],
                typical_session_duration=600,
            )
        except Exception as e:
            logger.error(f"Failed to generate persona: {e}")
            # Return default persona on error
            return CustomerPersona(
                persona_name="Default Persona",
                shopping_style="casual browser",
                browsing_pattern="Browses multiple categories",
                purchase_frequency="weekly",
                preferred_categories=["electronics"],
                typical_session_duration=300,
            )

    def generate_behavior_narrative(
        self, persona: CustomerPersona, customer_id: UUID | None = None
    ) -> BehaviorNarrative:
        """Generate a behavior narrative for a session based on persona."""
        try:
            prompt = f"""Generate a realistic shopping session narrative for a customer with:
- Persona: {persona.persona_name}
- Shopping style: {persona.shopping_style}
- Browsing pattern: {persona.browsing_pattern}
- Preferred categories: {", ".join(persona.preferred_categories)}

Create a session flow with 3-8 actions (e.g., 'view_homepage', 'search_for_product', 'view_product', 'add_to_cart', 'checkout').
Include the customer's motivation and the session outcome."""
            response = self.llm.invoke(prompt)
            content = response.content
            logger.debug(f"Generated behavior narrative: {content}")
            # Parse and return structured narrative
            # Simplified for now - in production use Instructor
            return BehaviorNarrative(
                session_flow=[
                    "view_homepage",
                    "search_for_product",
                    "view_product",
                    "add_to_cart",
                    "checkout",
                ],
                motivation="Looking for a specific product",
                outcome="purchase",
            )
        except Exception as e:
            logger.error(f"Failed to generate behavior narrative: {e}")
            return BehaviorNarrative(
                session_flow=["view_homepage", "browse_products"],
                motivation="General browsing",
                outcome="browsing",
            )

    def create_session_from_narrative(
        self,
        narrative: BehaviorNarrative,
        customer_id: UUID | None = None,
        persona: CustomerPersona | None = None,
    ) -> Session:
        """Create a session with events based on the behavior narrative."""
        session_start = datetime.utcnow() - timedelta(minutes=30)
        events = []
        duration = persona.typical_session_duration if persona else 600

        # Map narrative flow to session events
        event_type_mapping = {
            "view_homepage": EventType.PAGE_VIEW,
            "search_for_product": EventType.SEARCH,
            "view_product": EventType.PRODUCT_VIEW,
            "add_to_cart": EventType.ADD_TO_CART,
            "checkout": EventType.CHECKOUT_START,
            "browse_products": EventType.PAGE_VIEW,
        }

        current_time = session_start
        time_increment = duration // max(len(narrative.session_flow), 1)

        for i, action in enumerate(narrative.session_flow):
            event_type = event_type_mapping.get(action, EventType.PAGE_VIEW)
            current_time = session_start + timedelta(seconds=i * time_increment)

            search_query = None
            if event_type == EventType.SEARCH:
                search_query = (
                    narrative.motivation.split()[0] if narrative.motivation else "product"
                )

            event = SessionEvent(
                event_type=event_type,
                timestamp=current_time,
                product_id=None,
                page_url=f"/{action.replace('_', '-')}" if action != "view_homepage" else "/",
                search_query=search_query,
                metadata={"action": action, "narrative_step": i},
            )

            events.append(event)

        session_end = session_start + timedelta(seconds=duration)

        session = Session(
            customer_id=customer_id,
            events=events,
            started_at=session_start,
            ended_at=session_end,
            duration_seconds=duration,
            referrer="https://www.google.com",
            user_agent="Mozilla/5.0 (compatible; e-commerce-bot)",
            ip_address="192.168.1.1",
        )

        return session

    def simulate_customer_session(self, customer_id: UUID | None = None, **kwargs) -> Session:
        """Simulate a complete customer session."""
        # Generate persona
        persona = self.generate_persona(
            customer_age=kwargs.get("age"), customer_gender=kwargs.get("gender")
        )

        # Generate behavior narrative
        narrative = self.generate_behavior_narrative(persona, customer_id)

        # Create session from narrative
        session = self.create_session_from_narrative(narrative, customer_id, persona)

        logger.info(f"Generated session {session.session_id} for customer {customer_id}")
        return session


def main():
    """Example usage of the customer behavior agent."""
    if not settings.openai_api_key:
        logger.error("OpenAI API key is required")
        return

    agent = CustomerBehaviorAgent()
    session = agent.simulate_customer_session()
    print(f"Generated session: {session.session_id}")
    print(f"Events: {len(session.events)}")
    print(f"Duration: {session.duration_seconds} seconds")


if __name__ == "__main__":
    main()
