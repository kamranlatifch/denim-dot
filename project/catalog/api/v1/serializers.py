from rest_framework import serializers

from project.catalog.models import Category, Department, Fit, Product, ProductImage, SizeSystem, Wash


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ("label", "slug", "note")


class SizeSystemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SizeSystem
        fields = ("name", "waists", "lengths")


class CategorySerializer(serializers.ModelSerializer):
    department = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    size_system = SizeSystemSerializer(read_only=True)

    class Meta:
        model = Category
        fields = ("name", "slug", "department", "size_system", "show_in_menu")


class FitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fit
        fields = ("name", "slug", "note", "rise", "thigh", "opening_cm")


class WashSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wash
        fields = ("name", "slug", "swatch_hex")


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ("image", "alt")


class ProductListSerializer(serializers.ModelSerializer):
    category = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    fit = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    wash = WashSerializer(read_only=True)
    discount_percent = serializers.IntegerField(read_only=True)
    image = serializers.SerializerMethodField()
    in_stock = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "code",
            "name",
            "slug",
            "category",
            "fit",
            "wash",
            "badge",
            "price",
            "compare_at_price",
            "discount_percent",
            "image",
            "in_stock",
        )

    def get_image(self, obj):
        images = list(obj.images.all())  # prefetched by the view
        if not images:
            return None
        url = images[0].image.url
        request = self.context.get("request")
        return request.build_absolute_uri(url) if request else url

    def get_in_stock(self, obj):
        return any(item.quantity > 0 for item in obj.stock.all())  # prefetched by the view


class ProductDetailSerializer(ProductListSerializer):
    fit = FitSerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    stock = serializers.SerializerMethodField()

    class Meta(ProductListSerializer.Meta):
        fields = (
            *ProductListSerializer.Meta.fields,
            "fabric",
            "description",
            "images",
            "stock",
            "seo_title",
            "seo_description",
        )

    def get_stock(self, obj):
        """Availability per size cell. Quantities are capped so exact stock levels aren't exposed."""
        return [
            {"waist": s.waist, "length": s.length, "available": min(s.quantity, 10), "in_stock": s.quantity > 0}
            for s in obj.stock.all()
        ]
