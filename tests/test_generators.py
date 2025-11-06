"""Tests for data generation logic."""

import json
from unittest.mock import patch

import pytest

from generators.generate_data import (
    generate_customer_with_llm,
    generate_order_with_llm,
    generate_product_with_llm,
    save_to_file,
)
from schemas.models import Customer, Order, Product, ProductCategory


class TestDataGeneration:
    """Test data generation functions."""

    def test_generate_customer_without_llm(self):
        """Test customer generation without LLM."""
        with patch("generators.generate_data.client", None):
            customer = generate_customer_with_llm()
            assert isinstance(customer, Customer)
            assert customer.email
            assert customer.first_name
            assert customer.last_name

    def test_generate_product_without_llm(self):
        """Test product generation without LLM."""
        with patch("generators.generate_data.client", None):
            product = generate_product_with_llm()
            assert isinstance(product, Product)
            assert product.sku
            assert product.name
            assert product.price > 0

    def test_generate_order(self):
        """Test order generation."""
        customer = Customer(
            email="test@example.com",
            first_name="John",
            last_name="Doe",
        )
        from decimal import Decimal

        products = [
            Product(
                sku="SKU-1",
                name="Product 1",
                description="Test product",
                category=ProductCategory.ELECTRONICS,
                price=Decimal("50.00"),
            ),
            Product(
                sku="SKU-2",
                name="Product 2",
                description="Test product 2",
                category=ProductCategory.CLOTHING,
                price=Decimal("30.00"),
            ),
        ]

        with patch("generators.generate_data.client", None):
            order = generate_order_with_llm(customer, products)
            assert isinstance(order, Order)
            assert order.customer_id == customer.customer_id
            assert len(order.items) > 0
            assert order.total > 0

    def test_generate_order_no_products(self):
        """Test order generation fails with no products."""
        customer = Customer(
            email="test@example.com",
            first_name="John",
            last_name="Doe",
        )

        with pytest.raises(ValueError):
            generate_order_with_llm(customer, [])

    def test_save_to_file(self, tmp_path):
        """Test saving data to file."""
        customers = [
            Customer(
                email="test1@example.com",
                first_name="John",
                last_name="Doe",
            ),
            Customer(
                email="test2@example.com",
                first_name="Jane",
                last_name="Smith",
            ),
        ]

        filepath = tmp_path / "test_customers.json"
        save_to_file(customers, filepath)

        assert filepath.exists()
        with open(filepath, encoding="utf-8") as f:
            data = json.load(f)
            assert len(data) == 2
            assert data[0]["email"] == "test1@example.com"
