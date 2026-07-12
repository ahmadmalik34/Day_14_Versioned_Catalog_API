"""API routes, mounted once per version.

config/urls.py includes this under `api/<version>/`, so the SAME router serves
both `/api/v1/...` and `/api/v2/...`. URLPathVersioning reads that `<version>`
segment into `request.version`; the ViewSet does the rest.
"""
from rest_framework.routers import DefaultRouter

from .views import CategoryViewSet, ProductViewSet

router = DefaultRouter()
router.register('products', ProductViewSet, basename='product')
router.register('categories', CategoryViewSet, basename='category')

urlpatterns = router.urls
