from typing import ClassVar

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny

from project.catalog.models import Category, Department, Fit, Product, Wash
from project.core.paginations import PageNumberPagination

from .filters import ProductFilter
from .serializers import (
    CategorySerializer,
    DepartmentSerializer,
    FitSerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    WashSerializer,
)


class PublicReadOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes: ClassVar[list] = []
    permission_classes: ClassVar[list] = [AllowAny]
    filter_backends: ClassVar[list] = []
    pagination_class = None


class DepartmentViewSet(PublicReadOnlyViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    lookup_field = "slug"


class CategoryViewSet(PublicReadOnlyViewSet):
    queryset = Category.objects.filter(is_active=True).select_related("department", "size_system")
    serializer_class = CategorySerializer
    lookup_field = "slug"


class FitViewSet(PublicReadOnlyViewSet):
    queryset = Fit.objects.all()
    serializer_class = FitSerializer
    lookup_field = "slug"


class WashViewSet(PublicReadOnlyViewSet):
    queryset = Wash.objects.all()
    serializer_class = WashSerializer
    lookup_field = "slug"


class ProductViewSet(PublicReadOnlyViewSet):
    pagination_class = PageNumberPagination
    filter_backends: ClassVar[list] = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ProductFilter
    search_fields: ClassVar[list] = ["code", "name"]
    ordering_fields: ClassVar[list] = ["price", "created_at"]
    ordering: ClassVar[list] = ["-created_at"]
    lookup_field = "slug"

    def get_queryset(self):
        return (
            Product.objects.filter(is_live=True, category__is_active=True)
            .select_related("category", "fit", "wash")
            .prefetch_related("images", "stock")
        )

    def get_serializer_class(self):
        return ProductDetailSerializer if self.action == "retrieve" else ProductListSerializer
