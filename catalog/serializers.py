"""Serializers — the versioning story lives here.

The SAME Product model is exposed two ways, and the ViewSet picks the
serializer from `request.version`:

  • v1 (`ProductV1Serializer`)  — deliberately minimal & flat. Category is a
    plain string; no images, no links. This is the contract old clients rely
    on, so it must never change shape.
  • v2 (`ProductV2Serializer`)  — a HyperlinkedModelSerializer: a nested,
    *writable* category object, image + auto-generated thumbnail URLs, and
    HATEOAS-style `url` links. New features live here without breaking v1.
"""
from rest_framework import serializers

from .models import Category, Product


# ── Categories ───────────────────────────────────────────────────────
class CategorySerializer(serializers.HyperlinkedModelSerializer):
    """Nested inside v2 products AND served on its own at /categories/."""

    url = serializers.HyperlinkedIdentityField(view_name='category-detail')
    product_count = serializers.IntegerField(source='products.count', read_only=True)

    class Meta:
        model = Category
        fields = ['url', 'id', 'name', 'slug', 'tagline', 'product_count']
        read_only_fields = ['slug']


class NestedCategorySerializer(serializers.ModelSerializer):
    """A writable nested category — v2 clients send `{"name": "..."}` and we
    resolve or create it. `id`/`slug` are optional/derived; `url` is a
    read-only HATEOAS link back to the standalone category resource."""

    url = serializers.HyperlinkedIdentityField(
        view_name='category-detail', read_only=True)

    class Meta:
        model = Category
        fields = ['url', 'id', 'name', 'slug', 'tagline']
        read_only_fields = ['slug']
        extra_kwargs = {'name': {'validators': []}}  # allow existing names


# ── Products, v1 ─────────────────────────────────────────────────────
class ProductV1Serializer(serializers.ModelSerializer):
    # Read: category collapses to its name — the flat, simple v1 shape.
    category = serializers.CharField(source='category.name', read_only=True)
    # Write: v1 clients pass a category id.
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source='category', write_only=True)

    class Meta:
        model = Product
        fields = ['id', 'name', 'sku', 'category', 'category_id',
                  'price', 'stock', 'in_stock']


# ── Products, v2 ─────────────────────────────────────────────────────
class ProductV2Serializer(serializers.HyperlinkedModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name='product-detail')
    # Nested, writable category (create-or-attach on write, full object on read).
    category = NestedCategorySerializer()
    image = serializers.ImageField(read_only=True)
    thumbnail = serializers.ImageField(read_only=True)
    in_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Product
        fields = ['url', 'id', 'name', 'sku', 'category', 'price',
                  'description', 'stock', 'in_stock', 'image', 'thumbnail',
                  'created', 'updated']
        read_only_fields = ['created', 'updated']

    # ── writable nested create/update ───────────────────────────────
    def _resolve_category(self, data):
        """Attach to an existing category by name, or create a new one."""
        name = data.get('name')
        defaults = {'tagline': data.get('tagline', '')}
        category, _ = Category.objects.get_or_create(name=name, defaults=defaults)
        return category

    def create(self, validated_data):
        category = self._resolve_category(validated_data.pop('category'))
        return Product.objects.create(category=category, **validated_data)

    def update(self, instance, validated_data):
        if 'category' in validated_data:
            instance.category = self._resolve_category(validated_data.pop('category'))
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance


class ProductImageUploadSerializer(serializers.ModelSerializer):
    """Tiny serializer for the multipart image-upload action."""

    class Meta:
        model = Product
        fields = ['image']
