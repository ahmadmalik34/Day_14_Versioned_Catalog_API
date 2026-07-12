"""ViewSets — one code path, two API versions.

`ProductViewSet.get_serializer_class()` reads `self.request.version` (set by
URLPathVersioning from the /api/<version>/ segment) and returns the v1 or v2
serializer. The queryset, filtering and routing are shared; only the *shape*
of the payload changes between versions.
"""
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from .models import Category, Product
from .serializers import (CategorySerializer, ProductImageUploadSerializer,
                          ProductV1Serializer, ProductV2Serializer)


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related('category').all()

    def get_serializer_class(self):
        # The image-upload action brings its own (multipart) serializer.
        if self.action == 'upload_image':
            return ProductImageUploadSerializer
        # THE versioning switch: same view, different contract per version.
        if self.request.version == 'v2':
            return ProductV2Serializer
        return ProductV1Serializer

    def get_queryset(self):
        qs = super().get_queryset()
        category = self.request.query_params.get('category')
        if category:
            qs = qs.filter(category__slug=category)
        return qs

    @action(detail=True, methods=['post'],
            parser_classes=[MultiPartParser, FormParser],
            serializer_class=ProductImageUploadSerializer)
    def upload_image(self, request, pk=None, version=None):
        """POST /api/v2/products/<id>/upload_image/  (multipart, field: image)

        Demonstrates MultiPartParser. Saving the image fires the post_save
        signal, which generates the thumbnail — so the response already carries
        both URLs. (v1 has no image fields, so this is a v2-era feature.)
        """
        product = self.get_object()
        serializer = self.get_serializer(product, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        product.refresh_from_db()  # pick up the signal-generated thumbnail
        return Response(
            ProductV2Serializer(product, context=self.get_serializer_context()).data,
            status=status.HTTP_200_OK)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
