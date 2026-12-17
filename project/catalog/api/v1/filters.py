from django.db.models import Exists, F, OuterRef
from django_filters import rest_framework as filters

from project.catalog.models import Product, StockItem


class ProductFilter(filters.FilterSet):
    department = filters.CharFilter(field_name="category__department__slug")
    category = filters.CharFilter(field_name="category__slug")
    fit = filters.CharFilter(field_name="fit__slug")
    wash = filters.CharFilter(field_name="wash__slug")
    min_price = filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = filters.NumberFilter(field_name="price", lookup_expr="lte")
    on_sale = filters.BooleanFilter(method="filter_on_sale")
    # waist/length are applied together in filter_queryset so both match the same stock row.
    waist = filters.NumberFilter(method="noop")
    length = filters.NumberFilter(method="noop")

    class Meta:
        model = Product
        fields = []

    def noop(self, queryset, _name, _value):
        return queryset

    def filter_on_sale(self, queryset, _name, value):
        sale = {"compare_at_price__gt": F("price")}
        return queryset.filter(**sale) if value else queryset.exclude(**sale)

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        waist = self.form.cleaned_data.get("waist")
        length = self.form.cleaned_data.get("length")
        if waist is None and length is None:
            return queryset
        match = StockItem.objects.filter(product=OuterRef("pk"), quantity__gt=0)
        if waist is not None:
            match = match.filter(waist=waist)
        if length is not None:
            match = match.filter(length=length)
        return queryset.filter(Exists(match))
