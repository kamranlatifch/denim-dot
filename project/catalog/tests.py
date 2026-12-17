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


class CatalogAPITests(TestCase):
    def setUp(self):
        self.product = make_product(is_live=True)
        StockItem.objects.create(product=self.product, waist=30, length=30, quantity=1)
        StockItem.objects.create(product=self.product, waist=32, length=32, quantity=0)

    def test_list_is_public_and_paginated(self):
        res = self.client.get("/api/v1/catalog/products/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["count"], 1)
        row = res.json()["results"][0]
        self.assertEqual(row["code"], "DL4478")
        self.assertEqual(row["discount_percent"], 38)
        self.assertTrue(row["in_stock"])

    def test_hidden_products_are_not_listed(self):
        Product.objects.update(is_live=False)
        self.assertEqual(self.client.get("/api/v1/catalog/products/").json()["count"], 0)
        res = self.client.get(f"/api/v1/catalog/products/{self.product.slug}/")
        self.assertEqual(res.status_code, 404)

    def test_detail_includes_stock_matrix(self):
        res = self.client.get(f"/api/v1/catalog/products/{self.product.slug}/")
        self.assertEqual(res.status_code, 200)
        cells = {(c["waist"], c["length"]): c["in_stock"] for c in res.json()["stock"]}
        self.assertEqual(cells, {(30, 30): True, (32, 32): False})

    def test_size_filter_matches_same_stock_row(self):
        url = "/api/v1/catalog/products/"
        self.assertEqual(self.client.get(url, {"waist": 30, "length": 30}).json()["count"], 1)
        # W32 and L30 both exist on this product, but never together in stock.
        self.assertEqual(self.client.get(url, {"waist": 32, "length": 30}).json()["count"], 0)
        # W32 x L32 exists but is sold out.
        self.assertEqual(self.client.get(url, {"waist": 32, "length": 32}).json()["count"], 0)

    def test_filters_and_search(self):
        url = "/api/v1/catalog/products/"
        self.assertEqual(self.client.get(url, {"fit": "relaxed"}).json()["count"], 1)
        self.assertEqual(self.client.get(url, {"fit": "slim"}).json()["count"], 0)
        self.assertEqual(self.client.get(url, {"max_price": 2000}).json()["count"], 0)
        self.assertEqual(self.client.get(url, {"on_sale": "true"}).json()["count"], 1)
        self.assertEqual(self.client.get(url, {"search": "dl4478"}).json()["count"], 1)

    def test_lookup_endpoints(self):
        for name in ("departments", "categories", "fits", "washes"):
            res = self.client.get(f"/api/v1/catalog/{name}/")
            self.assertEqual(res.status_code, 200, name)
            self.assertEqual(len(res.json()), 1, name)

    def test_list_query_count_is_constant(self):
        for i in range(5):
            p = make_product_copy(self.product, i)
            StockItem.objects.create(product=p, waist=30, length=30, quantity=2)
        with self.assertNumQueries(4):  # count, products, images, stock
            self.client.get("/api/v1/catalog/products/")


def make_product_copy(product, i):
    return Product.objects.create(
        code=f"X{i}",
        name=f"Copy {i}",
        slug=f"copy-{i}",
        category=product.category,
        fit=product.fit,
        wash=product.wash,
        price=1000,
        is_live=True,
    )
