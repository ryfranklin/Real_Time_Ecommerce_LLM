"""Tests for Pydantic data contract validation."""

from decimal import Decimal
from uuid import uuid4

import pytest

from schemas.models import (
    Customer,
    CustomerPreference,
    Enrichment,
    EventType,
    IntentType,
    Order,
    OrderItem,
    Product,
    ProductCategory,
    SentimentType,
    Session,
    SessionEvent,
)


class TestCustomer:
    """Test Customer model validation."""

    def test_customer_creation(self):
        """Test creating a valid customer."""
        customer = Customer(
            email="test@example.com",
            first_name="John",
            last_name="Doe",
        )
        assert customer.email == "test@example.com"
        assert customer.customer_id is not None

    def test_customer_email_validation(self):
        """Test email validation."""
        with pytest.raises(ValueError):
            Customer(email="invalid-email", first_name="John", last_name="Doe")

    def test_customer_email_lowercase(self):
        """Test email is converted to lowercase."""
        customer = Customer(email="Test@Example.COM", first_name="John", last_name="Doe")
        assert customer.email == "test@example.com"

    def test_customer_preferences(self):
        """Test customer preferences."""
        preferences = CustomerPreference(
            categories=["electronics", "clothing"],
            price_range_min=Decimal("10.00"),
            price_range_max=Decimal("100.00"),
        )
        customer = Customer(
            email="test@example.com",
            first_name="John",
            last_name="Doe",
            preferences=preferences,
        )
        assert len(customer.preferences.categories) == 2


class TestProduct:
    """Test Product model validation."""

    def test_product_creation(self):
        """Test creating a valid product."""
        product = Product(
            sku="SKU-123",
            name="Test Product",
            description="A test product",
            category=ProductCategory.ELECTRONICS,
            price=Decimal("99.99"),
        )
        assert product.product_id is not None
        assert product.price == Decimal("99.99")

    def test_product_price_validation(self):
        """Test price must be positive."""
        with pytest.raises(ValueError):
            Product(
                sku="SKU-123",
                name="Test Product",
                description="A test product",
                category=ProductCategory.ELECTRONICS,
                price=Decimal("-10.00"),
            )

    def test_product_rating_validation(self):
        """Test rating must be between 0 and 5."""
        with pytest.raises(ValueError):
            Product(
                sku="SKU-123",
                name="Test Product",
                description="A test product",
                category=ProductCategory.ELECTRONICS,
                price=Decimal("99.99"),
                rating=Decimal("6.0"),
            )


class TestOrder:
    """Test Order model validation."""

    def test_order_creation(self):
        """Test creating a valid order."""
        product_id = uuid4()
        customer_id = uuid4()

        items = [
            OrderItem(
                product_id=product_id,
                product_name="Test Product",
                quantity=2,
                unit_price=Decimal("50.00"),
                subtotal=Decimal("100.00"),
            )
        ]

        order = Order(
            customer_id=customer_id,
            items=items,
            subtotal=Decimal("100.00"),
            tax=Decimal("8.00"),
            shipping=Decimal("5.00"),
            discount=Decimal("0.00"),
            total=Decimal("113.00"),
        )
        assert order.order_id is not None
        assert len(order.items) == 1

    def test_order_total_validation(self):
        """Test order total calculation validation."""
        product_id = uuid4()
        customer_id = uuid4()

        items = [
            OrderItem(
                product_id=product_id,
                product_name="Test Product",
                quantity=1,
                unit_price=Decimal("100.00"),
                subtotal=Decimal("100.00"),
            )
        ]

        with pytest.raises(ValueError):
            Order(
                customer_id=customer_id,
                items=items,
                subtotal=Decimal("100.00"),
                tax=Decimal("8.00"),
                shipping=Decimal("5.00"),
                discount=Decimal("0.00"),
                total=Decimal("200.00"),  # Incorrect total
            )

    def test_order_item_subtotal_validation(self):
        """Test order item subtotal validation."""
        product_id = uuid4()

        with pytest.raises(ValueError):
            OrderItem(
                product_id=product_id,
                product_name="Test Product",
                quantity=2,
                unit_price=Decimal("50.00"),
                subtotal=Decimal("150.00"),  # Should be 100.00
            )


class TestSession:
    """Test Session model validation."""

    def test_session_creation(self):
        """Test creating a valid session."""
        session = Session(
            customer_id=uuid4(),
            events=[],
        )
        assert session.session_id is not None
        assert session.started_at is not None

    def test_session_event_creation(self):
        """Test creating session events."""
        event = SessionEvent(
            event_type=EventType.PAGE_VIEW,
            page_url="/home",
        )
        assert event.event_id is not None
        assert event.event_type == EventType.PAGE_VIEW

    def test_session_ended_at_validation(self):
        """Test ended_at must be after started_at."""
        from datetime import datetime, timedelta

        started_at = datetime.utcnow()
        ended_at = started_at - timedelta(hours=1)  # ended_at before started_at

        with pytest.raises(ValueError):
            Session(
                customer_id=uuid4(),
                events=[],
                started_at=started_at,
                ended_at=ended_at,
            )


class TestEnrichment:
    """Test Enrichment model validation."""

    def test_enrichment_creation(self):
        """Test creating an enrichment."""
        enrichment = Enrichment(
            entity_type="product",
            entity_id=uuid4(),
            summary="Test summary",
            sentiment=SentimentType.POSITIVE,
            sentiment_score=Decimal("0.8"),
            intent=IntentType.PURCHASE,
            intent_confidence=Decimal("0.9"),
        )
        assert enrichment.enrichment_id is not None
        assert enrichment.sentiment == SentimentType.POSITIVE

    def test_enrichment_sentiment_score_validation(self):
        """Test sentiment score must be between -1 and 1."""
        with pytest.raises(ValueError):
            Enrichment(
                entity_type="product",
                entity_id=uuid4(),
                sentiment_score=Decimal("1.5"),  # Invalid
            )

    def test_enrichment_intent_confidence_validation(self):
        """Test intent confidence must be between 0 and 1."""
        with pytest.raises(ValueError):
            Enrichment(
                entity_type="product",
                entity_id=uuid4(),
                intent_confidence=Decimal("1.5"),  # Invalid
            )
