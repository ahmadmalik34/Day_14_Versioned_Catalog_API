"""Root URL configuration for the Versioned Product Catalog API project.

The `<version>` segment (v1 / v2) is what URLPathVersioning reads. Both
versions mount the SAME router — see catalog/api_urls.py.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path

urlpatterns = [
    path('admin/', admin.site.urls),
    # /api/v1/... and /api/v2/... → the version is captured here.
    re_path(r'^api/(?P<version>v1|v2)/', include('catalog.api_urls')),
    path('api-auth/', include('rest_framework.urls')),  # browsable-API login
    path('', include('catalog.frontend_urls')),
]

# Serve uploaded media (product images + thumbnails) in development.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
