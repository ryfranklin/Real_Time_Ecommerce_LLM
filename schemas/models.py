"""Pydantic models for e-commerce data structures."""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class CustomerPreference(BaseModel):
    """Customer preferences and interests."""

    categories: list[str] = Field(default_factory=list, description="Preferred product categories")
    price_range_min: Decimal | None = Field(None, description="Minimum preferred price")
    price_range_max: Decimal | None = Field(None, description="Maximum preferred price")
    brand_preferences: list[str] = Field(default_factory=list, description="Preferred brands")


class Customer(BaseModel):
    """Customer profile with demographics and behavior patterns."""

    customer_id: UUID = Field(default_factory=uuid4, description="Unique customer identifier")
    email: str = Field(..., description="Customer email address")
    first_name: str = Field(..., description="Customer first name")
    last_name: str = Field(..., description="Customer last name")
    phone: str | None = Field(None, description="Customer phone number")
    address: str | None = Field(None, description="Customer address")
    city: str | None = Field(None, description="Customer city")
    state: str | None = Field(None, description="Customer state/province")
    country: str = Field(default="US", description="Customer country")
    postal_code: str | None = Field(None, description="Postal/ZIP code")
    date_of_birth: datetime | None = Field(None, description="Date of birth")
    age: int | None = Field(None, ge=0, le=150, description="Customer age")
    gender: str | None = Field(None, description="Customer gender")
    preferences: CustomerPreference = Field(
        default_factory=lambda: CustomerPreference(
            categories=[],
            price_range_min=None,
            price_range_max=None,
            brand_preferences=[],
        ),
        description="Customer preferences",
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Account creation timestamp"
    )
    last_active: datetime = Field(
        default_factory=datetime.utcnow, description="Last active timestamp"
    )

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        """Validate email format."""
        if "@" not in v:
            raise ValueError("Invalid email format")
        return v.lower()


class ProductCategory(str, Enum):
    """Product category enumeration."""

    ELECTRONICS = "electronics"
    CLOTHING = "clothing"
    HOME_GARDEN = "home_garden"
    SPORTS = "sports"
    BOOKS = "books"
    TOYS = "toys"
    BEAUTY = "beauty"
    FOOD = "food"
    AUTOMOTIVE = "automotive"
    HEALTH = "health"


class Product(BaseModel):
    """Product catalog item."""

    product_id: UUID = Field(default_factory=uuid4, description="Unique product identifier")
    sku: str = Field(..., description="Stock keeping unit")
    name: str = Field(..., description="Product name")
    description: str = Field(..., description="Product description")
    category: ProductCategory = Field(..., description="Product category")
    brand: str | None = Field(None, description="Product brand")
    price: Decimal = Field(..., gt=0, description="Product price")
    currency: str = Field(default="USD", description="Currency code")
    inventory_count: int = Field(default=0, ge=0, description="Available inventory")
    rating: Decimal | None = Field(None, ge=0, le=5, description="Average rating (0-5)")
    review_count: int = Field(default=0, ge=0, description="Number of reviews")
    tags: list[str] = Field(default_factory=list, description="Product tags")
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Product creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Last update timestamp"
    )


class OrderStatus(str, Enum):
    """Order status enumeration."""

    PENDING = "pending"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class OrderItem(BaseModel):
    """Individual item within an order."""

    product_id: UUID = Field(..., description="Product identifier")
    product_name: str = Field(..., description="Product name at time of purchase")
    quantity: int = Field(..., gt=0, description="Quantity ordered")
    unit_price: Decimal = Field(..., gt=0, description="Price per unit")
    subtotal: Decimal = Field(..., gt=0, description="Line item subtotal")

    @field_validator("subtotal")
    @classmethod
    def validate_subtotal(cls, v: Decimal, info) -> Decimal:
        """Validate subtotal matches quantity * unit_price."""
        if info.data.get("quantity") and info.data.get("unit_price"):
            expected = Decimal(str(info.data["quantity"])) * Decimal(str(info.data["unit_price"]))
            if abs(v - expected) > Decimal("0.01"):
                raise ValueError(f"Subtotal {v} does not match quantity * unit_price {expected}")
        return v


class Order(BaseModel):
    """Customer order transaction."""

    order_id: UUID = Field(default_factory=uuid4, description="Unique order identifier")
    customer_id: UUID = Field(..., description="Customer identifier")
    items: list[OrderItem] = Field(..., min_length=1, description="Order items")
    subtotal: Decimal = Field(..., gt=0, description="Order subtotal")
    tax: Decimal = Field(default=Decimal("0.00"), ge=0, description="Tax amount")
    shipping: Decimal = Field(default=Decimal("0.00"), ge=0, description="Shipping cost")
    discount: Decimal = Field(default=Decimal("0.00"), ge=0, description="Discount amount")
    total: Decimal = Field(..., gt=0, description="Order total")
    currency: str = Field(default="USD", description="Currency code")
    status: OrderStatus = Field(default=OrderStatus.PENDING, description="Order status")
    payment_method: str | None = Field(None, description="Payment method")
    shipping_address: str | None = Field(None, description="Shipping address")
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Order creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Last update timestamp"
    )

    @field_validator("total")
    @classmethod
    def validate_total(cls, v: Decimal, info) -> Decimal:
        """Validate total matches subtotal + tax + shipping - discount."""
        if all(k in info.data for k in ["subtotal", "tax", "shipping", "discount"]):
            expected = (
                Decimal(str(info.data["subtotal"]))
                + Decimal(str(info.data["tax"]))
                + Decimal(str(info.data["shipping"]))
                - Decimal(str(info.data["discount"]))
            )
            if abs(v - expected) > Decimal("0.01"):
                raise ValueError(f"Total {v} does not match calculated total {expected}")
        return v


class EventType(str, Enum):
    """Session event type enumeration."""

    PAGE_VIEW = "page_view"
    PRODUCT_VIEW = "product_view"
    ADD_TO_CART = "add_to_cart"
    REMOVE_FROM_CART = "remove_from_cart"
    CHECKOUT_START = "checkout_start"
    CHECKOUT_COMPLETE = "checkout_complete"
    SEARCH = "search"
    FILTER = "filter"
    REVIEW = "review"


class SessionEvent(BaseModel):
    """Individual event within a customer session."""

    event_id: UUID = Field(default_factory=uuid4, description="Unique event identifier")
    event_type: EventType = Field(..., description="Type of event")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event timestamp")
    product_id: UUID | None = Field(None, description="Associated product ID")
    page_url: str | None = Field(None, description="Page URL")
    search_query: str | None = Field(None, description="Search query")
    metadata: dict = Field(default_factory=dict, description="Additional event metadata")


class Session(BaseModel):
    """Customer browsing session with events."""

    session_id: UUID = Field(default_factory=uuid4, description="Unique session identifier")
    customer_id: UUID | None = Field(None, description="Customer identifier (if logged in)")
    events: list[SessionEvent] = Field(default_factory=list, description="Session events")
    started_at: datetime = Field(
        default_factory=datetime.utcnow, description="Session start timestamp"
    )
    ended_at: datetime | None = Field(None, description="Session end timestamp")
    duration_seconds: int | None = Field(None, ge=0, description="Session duration in seconds")
    referrer: str | None = Field(None, description="Referrer URL")
    user_agent: str | None = Field(None, description="User agent string")
    ip_address: str | None = Field(None, description="IP address")

    @field_validator("ended_at")
    @classmethod
    def validate_ended_at(cls, v: datetime | None, info) -> datetime | None:
        """Validate ended_at is after started_at."""
        if v and "started_at" in info.data:
            if v < info.data["started_at"]:
                raise ValueError("ended_at must be after started_at")
        return v


class SentimentType(str, Enum):
    """Sentiment classification."""

    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class IntentType(str, Enum):
    """Intent classification."""

    PURCHASE = "purchase"
    BROWSING = "browsing"
    SUPPORT = "support"
    COMPARISON = "comparison"
    ABANDONMENT = "abandonment"


class Enrichment(BaseModel):
    """LLM-generated enrichment data."""

    enrichment_id: UUID = Field(default_factory=uuid4, description="Unique enrichment identifier")
    entity_type: str = Field(..., description="Type of entity (customer, product, order, session)")
    entity_id: UUID = Field(..., description="Associated entity identifier")
    summary: str | None = Field(None, description="LLM-generated summary")
    sentiment: SentimentType | None = Field(None, description="Sentiment classification")
    sentiment_score: Decimal | None = Field(
        None, ge=-1, le=1, description="Sentiment score (-1 to 1)"
    )
    intent: IntentType | None = Field(None, description="Intent classification")
    intent_confidence: Decimal | None = Field(
        None, ge=0, le=1, description="Intent confidence (0 to 1)"
    )
    keywords: list[str] = Field(default_factory=list, description="Extracted keywords")
    metadata: dict = Field(default_factory=dict, description="Additional enrichment metadata")
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Enrichment timestamp"
    )
