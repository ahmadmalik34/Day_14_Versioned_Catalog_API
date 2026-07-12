"""Domain models for the Versioned Product Catalog.

Two tables — a Category has many Products. The `image`/`thumbnail` pair is the
file-upload story: you upload `image`, and a `post_save` signal (see
`signals.py`) generates `thumbnail` automatically with Pillow.
"""
from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    tagline = models.CharField(max_length=140, blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Product(models.Model):
    name = models.CharField(max_length=140)
    sku = models.CharField('SKU', max_length=32, unique=True)
    category = models.ForeignKey(
        Category, related_name='products', on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    description = models.TextField(blank=True)
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    # Filled in automatically by the post_save signal — never edited by hand.
    thumbnail = models.ImageField(upload_to='products/thumbs/', blank=True, null=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return f'{self.name} ({self.sku})'

    @property
    def in_stock(self):
        return self.stock > 0
