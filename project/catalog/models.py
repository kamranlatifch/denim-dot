from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, Sum


class Department(models.Model):
    """Top-level group (Men, Women, Boys, Girls) used for storefront tiles and filters."""

    label = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(unique=True)
    note = models.CharField(max_length=120, blank=True)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "label"]

    def __str__(self):
        return self.label


class SizeSystem(models.Model):
    """Waists (and optionally lengths) a category is sold in. No lengths = single dimension."""

    name = models.CharField(max_length=60, unique=True)
    waists = models.JSONField(default=list, help_text="e.g. [30, 32, 34]")
    lengths = models.JSONField(default=list, blank=True, help_text="e.g. [28, 30, 32]; empty = no length")

    def __str__(self):
        return self.name

    def clean(self):
        for field in ("waists", "lengths"):
            values = getattr(self, field)
            if not isinstance(values, list) or not all(isinstance(v, int) and v > 0 for v in values):
                raise ValidationError({field: "Must be a list of positive whole numbers."})
        if not self.waists:
            raise ValidationError({"waists": "At least one waist size is required."})

    @property
    def has_length(self) -> bool:
        return bool(self.lengths)

    def cells(self) -> list[tuple[int, int]]:
        """Every (waist, length) combination. Length is 0 when the system has no length."""
        lengths = self.lengths or [0]
        return [(w, length) for w in self.waists for length in lengths]


class Category(models.Model):
    name = models.CharField(max_length=80)
    slug = models.SlugField(unique=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="categories")
    size_system = models.ForeignKey(SizeSystem, on_delete=models.PROTECT, related_name="categories")
    show_in_menu = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["department__position", "position", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Fit(models.Model):
    name = models.CharField(max_length=40, unique=True)
    slug = models.SlugField(unique=True)
    note = models.CharField(max_length=120, blank=True)
    rise = models.CharField(max_length=20, blank=True)
    thigh = models.CharField(max_length=20, blank=True)
    opening_cm = models.PositiveSmallIntegerField(null=True, blank=True)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "name"]

    def __str__(self):
        return self.name


class Wash(models.Model):
    name = models.CharField(max_length=40, unique=True)
    slug = models.SlugField(unique=True)
    swatch_hex = models.CharField(max_length=7, default="#4a6fa5")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    fit = models.ForeignKey(Fit, on_delete=models.PROTECT, related_name="products")
    wash = models.ForeignKey(Wash, on_delete=models.PROTECT, related_name="products")
    fabric = models.CharField(max_length=120, blank=True)
    badge = models.CharField(max_length=30, blank=True)
    description = models.TextField(blank=True)
    # Whole rupees: PKR has no minor unit in practice, so integers avoid decimal rounding bugs.
    price = models.PositiveIntegerField()
    compare_at_price = models.PositiveIntegerField(null=True, blank=True)
    is_live = models.BooleanField(default=False)
    seo_title = models.CharField(max_length=70, blank=True)
    seo_description = models.CharField(max_length=170, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(compare_at_price__isnull=True) | Q(compare_at_price__gte=models.F("price")),
                name="product_compare_at_gte_price",
            ),
        ]

    def __str__(self):
        return f"{self.code} · {self.name}"

    @property
    def discount_percent(self) -> int:
        if not self.compare_at_price or self.compare_at_price <= self.price:
            return 0
        return round((self.compare_at_price - self.price) * 100 / self.compare_at_price)

    @property
    def total_stock(self) -> int:
        return self.stock.aggregate(total=Sum("quantity"))["total"] or 0

    def available(self, waist: int, length: int = 0) -> int:
        item = self.stock.filter(waist=waist, length=length).first()
        return item.quantity if item else 0


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/")
    alt = models.CharField(max_length=160, blank=True)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]


class StockItem(models.Model):
    """Stock for one waist x length cell of a product. length=0 means the size has no length."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="stock")
    waist = models.PositiveSmallIntegerField()
    length = models.PositiveSmallIntegerField(default=0)
    quantity = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["waist", "length"]
        constraints = [
            models.UniqueConstraint(fields=["product", "waist", "length"], name="stock_unique_cell"),
        ]

    def __str__(self):
        size = f"W{self.waist}×L{self.length}" if self.length else f"{self.waist}"
        return f"{self.product.code} {size}: {self.quantity}"
