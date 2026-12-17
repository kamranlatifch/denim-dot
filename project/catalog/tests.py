from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Category, Department, Fit, Product, SizeSystem, StockItem, Wash


def make_product(**overrides):
    dept = Department.objects.create(label="Men", slug="men")
    size = SizeSystem.objects.create(name="Men W×L", waists=[30, 32], lengths=[30, 32])
    cat = Category.objects.create(name="Men's jeans", slug="mens-jeans", department=dept, size_system=size)
    fit = Fit.objects.create(name="Relaxed", slug="relaxed")
    wash = Wash.objects.create(name="Medium blue", slug="medium-blue")
    data = {
        "code": "DL4478",
        "name": "Men's Relaxed Bootcut Jean",
        "slug": "mens-relaxed-bootcut-jean",
        "category": cat,
        "fit": fit,
        "wash": wash,
        "price": 2850,
        "compare_at_price": 4600,
    }
    data.update(overrides)
    return Product.objects.create(**data)


class SizeSystemTests(TestCase):
    def test_cells_cover_every_waist_length_pair(self):
        size = SizeSystem(name="x", waists=[30, 32], lengths=[28, 30])
        self.assertEqual(size.cells(), [(30, 28), (30, 30), (32, 28), (32, 30)])

    def test_single_dimension_uses_length_zero(self):
        size = SizeSystem(name="kids", waists=[4, 6])
        self.assertFalse(size.has_length)
        self.assertEqual(size.cells(), [(4, 0), (6, 0)])

    def test_clean_rejects_bad_values(self):
        with self.assertRaises(ValidationError):
            SizeSystem(name="bad", waists=["a"]).clean()
        with self.assertRaises(ValidationError):
            SizeSystem(name="empty", waists=[]).clean()


class ProductTests(TestCase):
    def test_discount_percent(self):
        self.assertEqual(make_product().discount_percent, 38)

    def test_no_discount_without_compare_at(self):
        self.assertEqual(make_product(compare_at_price=None).discount_percent, 0)

    def test_compare_at_cannot_be_below_price(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_product(compare_at_price=1000)

    def test_stock_cells_are_unique_and_summed(self):
        product = make_product()
        StockItem.objects.create(product=product, waist=30, length=30, quantity=1)
        StockItem.objects.create(product=product, waist=32, length=32, quantity=4)
        with self.assertRaises(IntegrityError), transaction.atomic():
            StockItem.objects.create(product=product, waist=30, length=30, quantity=9)
        self.assertEqual(product.total_stock, 5)
        self.assertEqual(product.available(30, 30), 1)
        self.assertEqual(product.available(32, 30), 0)
