from rest_framework.routers import DefaultRouter

from .views import CategoryViewSet, DepartmentViewSet, FitViewSet, ProductViewSet, WashViewSet


router = DefaultRouter()
router.register("departments", DepartmentViewSet, basename="department")
router.register("categories", CategoryViewSet, basename="category")
router.register("fits", FitViewSet, basename="fit")
router.register("washes", WashViewSet, basename="wash")
router.register("products", ProductViewSet, basename="product")

urlpatterns = router.urls
