"""Data generation using Faker and GPT-4o for realistic e-commerce data."""

import argparse
import json
import logging
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from faker import Faker
from openai import OpenAI

from config import settings
from schemas.models import (
    Customer,
    CustomerPreference,
    Order,
    OrderItem,
    OrderStatus,
    Product,
    ProductCategory,
)

logging.basicConfig(level=getattr(logging, settings.log_level))
logger = logging.getLogger(__name__)

fake = Faker()
client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

# Product categories mapping for Faker
CATEGORY_MAPPING = {
    ProductCategory.ELECTRONICS: "electronics",
    ProductCategory.CLOTHING: "fashion",
    ProductCategory.HOME_GARDEN: "home",
    ProductCategory.SPORTS: "sports",
    ProductCategory.BOOKS: "books",
    ProductCategory.TOYS: "toys",
    ProductCategory.BEAUTY: "beauty",
    ProductCategory.FOOD: "food",
    ProductCategory.AUTOMOTIVE: "automotive",
    ProductCategory.HEALTH: "health",
}


def generate_customer_with_llm() -> Customer:
    """Generate a customer profile using Faker and enhance with LLM."""
    # Base customer data from Faker
    dob = fake.date_of_birth(minimum_age=18, maximum_age=80)
    dob_datetime = datetime.combine(dob, datetime.min.time())

    customer = Customer(
        email=fake.email(),
        first_name=fake.first_name(),
        last_name=fake.last_name(),
        phone=fake.phone_number(),
        address=fake.address(),
        city=fake.city(),
        state=fake.state(),
        country=fake.country(),
        postal_code=fake.zipcode(),
        date_of_birth=dob_datetime,
        age=fake.random_int(min=18, max=80),
        gender=fake.random_element(elements=("Male", "Female", "Other", None)),
    )

    # Generate preferences
    categories = [cat.value for cat in ProductCategory]
    customer.preferences = CustomerPreference(
        categories=list(
            fake.random_elements(
                elements=categories, length=fake.random_int(min=1, max=4), unique=True
            )
        ),
        price_range_min=Decimal(str(fake.random_int(min=10, max=100))),
        price_range_max=Decimal(str(fake.random_int(min=100, max=1000))),
        brand_preferences=list(fake.words(nb=3)),
    )

    # Enhance with LLM if available
    if client:
        try:
            prompt = f"""Generate a brief customer persona description for:
- Name: {customer.first_name} {customer.last_name}
- Age: {customer.age}
- Location: {customer.city}, {customer.state}
- Preferred categories: {", ".join(customer.preferences.categories)}

Provide a 2-3 sentence persona description that captures their shopping behavior and motivations."""
            response = client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=150,
                temperature=0.7,
            )
            persona = response.choices[0].message.content
            logger.debug(f"Generated persona for {customer.email}: {persona}")
        except Exception as e:
            logger.warning(f"Failed to enhance customer with LLM: {e}")

    return customer


def generate_product_with_llm() -> Product:
    """Generate a product using Faker and enhance description with LLM."""
    category = fake.random_element(elements=list(ProductCategory))
    base_price = Decimal(str(fake.random_int(min=10, max=500)))

    # Generate base product data
    product = Product(
        sku=fake.bothify(text="SKU-####-???", letters="ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
        name=fake.catch_phrase(),
        description=fake.text(max_nb_chars=200),
        category=category,
        brand=fake.company(),
        price=base_price,
        inventory_count=fake.random_int(min=0, max=1000),
        rating=Decimal(str(round(fake.random.uniform(3.0, 5.0), 1))),
        review_count=fake.random_int(min=0, max=500),
        tags=fake.words(nb=5),
    )

    # Enhance description with LLM if available
    if client:
        try:
            prompt = f"""Write a compelling 2-3 sentence product description for:
- Product name: {product.name}
- Category: {category.value}
- Brand: {product.brand}
- Price: ${product.price}

Make it engaging and highlight key features."""
            response = client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=150,
                temperature=0.8,
            )
            description = response.choices[0].message.content
            if description:
                product.description = description
            logger.debug(f"Enhanced product description for {product.sku}")
        except Exception as e:
            logger.warning(f"Failed to enhance product with LLM: {e}")

    return product


def generate_order_with_llm(customer: Customer, products: list[Product]) -> Order:
    """Generate an order using Faker and enhance with LLM-generated purchase motivation."""
    if not products:
        raise ValueError("At least one product is required to generate an order")

    # Select random products for the order
    num_items = fake.random_int(min=1, max=min(5, len(products)))
    selected_products = fake.random_elements(elements=products, length=num_items, unique=True)

    # Generate order items
    items = []
    for prod in selected_products:
        quantity = fake.random_int(min=1, max=3)
        unit_price = prod.price
        items.append(
            OrderItem(
                product_id=prod.product_id,
                product_name=prod.name,
                quantity=quantity,
                unit_price=unit_price,
                subtotal=Decimal(str(quantity)) * unit_price,
            )
        )

    # Calculate totals
    subtotal = sum(item.subtotal for item in items)
    tax = Decimal(str(round(float(subtotal) * 0.08, 2)))  # 8% tax
    shipping = Decimal(str(fake.random_int(min=0, max=15)))
    discount = (
        Decimal("0.00")
        if fake.boolean(chance_of_getting_true=30)
        else Decimal(str(fake.random_int(min=5, max=50)))
    )
    total = subtotal + tax + shipping - discount

    order = Order(
        customer_id=customer.customer_id,
        items=items,
        subtotal=Decimal(str(subtotal)),
        tax=tax,
        shipping=shipping,
        discount=discount,
        total=total,
        status=fake.random_element(elements=list(OrderStatus)),
        payment_method=fake.random_element(
            elements=("Credit Card", "PayPal", "Apple Pay", "Debit Card")
        ),
        shipping_address=customer.address,
    )

    # Enhance with LLM purchase motivation if available
    if client:
        try:
            prompt = f"""Generate a brief purchase motivation/context for this order:
- Customer: {customer.first_name} {customer.last_name}, Age {customer.age}
- Items: {", ".join([item.product_name for item in items])}
- Total: ${order.total}

Provide a 1-2 sentence explanation of why this customer made this purchase."""
            response = client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=100,
                temperature=0.7,
            )
            motivation = response.choices[0].message.content
            logger.debug(f"Generated purchase motivation for order {order.order_id}: {motivation}")
        except Exception as e:
            logger.warning(f"Failed to enhance order with LLM: {e}")

    return order


def save_to_file(data: list, filepath: Path) -> None:
    """Save generated data to JSON file."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w") as f:
        json.dump(
            [
                item.model_dump(mode="json") if hasattr(item, "model_dump") else item
                for item in data
            ],
            f,
            indent=2,
            default=str,
        )
    logger.info(f"Saved {len(data)} records to {filepath}")


def generate_data(count: int = 100) -> None:
    """Generate synthetic e-commerce data."""
    logger.info(f"Starting data generation for {count} entities...")

    # Generate products first (needed for orders)
    logger.info("Generating products...")
    products = [
        generate_product_with_llm() for _ in range(count * 2)
    ]  # Generate more products than needed
    save_to_file(products, settings.data_raw_path / "products.json")

    # Generate customers
    logger.info("Generating customers...")
    customers = [generate_customer_with_llm() for _ in range(count)]
    save_to_file(customers, settings.data_raw_path / "customers.json")

    # Generate orders
    logger.info("Generating orders...")
    orders = []
    for customer in customers:
        if fake.boolean(chance_of_getting_true=60):  # 60% of customers have orders
            num_orders = fake.random_int(min=1, max=3)
            for _ in range(num_orders):
                try:
                    order = generate_order_with_llm(customer, products)
                    orders.append(order)
                except Exception as e:
                    logger.warning(f"Failed to generate order: {e}")
                    continue

    save_to_file(orders, settings.data_raw_path / "orders.json")
    logger.info(
        f"Data generation complete! Generated {len(products)} products, {len(customers)} customers, {len(orders)} orders"
    )


def main():
    """CLI entry point for data generation."""
    parser = argparse.ArgumentParser(description="Generate synthetic e-commerce data")
    parser.add_argument(
        "--count", type=int, default=100, help="Number of entities to generate (default: 100)"
    )
    args = parser.parse_args()

    if not settings.openai_api_key:
        logger.warning("OpenAI API key not set. LLM enhancements will be skipped.")

    generate_data(count=args.count)


if __name__ == "__main__":
    main()
