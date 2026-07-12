"""API tests for the Day 14 Versioned Product Catalog.

Covers the four headline concepts: URL-path versioning (v1 vs v2 payload
shapes), writable nested serializers, the post_save thumbnail signal on image
upload, and the custom exception handler's consistent error envelope.
"""
import shutil
import tempfile
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Product

_MEDIA = tempfile.mkdtemp()


def png_upload(name='orbit.png', color=(80, 120, 200)):
    buf = BytesIO()
    Image.new('RGB', (300, 300), color).save(buf, 'PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


@override_settings(MEDIA_ROOT=_MEDIA)
class CatalogAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.audio = Category.objects.create(name='Audio', tagline='Sound.')
        cls.p = Product.objects.create(
            name='Orbit Headphones', sku='AUD-1', category=cls.audio,
            price='199.00', stock=5, description='Nice cans.')

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(_MEDIA, ignore_errors=True)

    # ── Versioning ─────────────────────────────────────────────────
    def test_v1_is_flat(self):
        res = self.client.get('/api/v1/products/')
        item = res.data['results'][0]
        self.assertEqual(item['category'], 'Audio')          # a plain string
        self.assertNotIn('image', item)                      # no v2 fields
        self.assertNotIn('url', item)

    def test_v2_is_nested_and_hyperlinked(self):
        res = self.client.get('/api/v2/products/')
        item = res.data['results'][0]
        self.assertEqual(item['category']['name'], 'Audio')  # nested object
        self.assertIn('/api/v2/products/', item['url'])      # version-aware link
        self.assertIn('image', item)

    def test_request_version_is_read(self):
        res = self.client.get('/api/v2/products/99999/')
        self.assertEqual(res.data['error']['version'], 'v2')

    def test_unknown_version_404(self):
        res = self.client.get('/api/v9/products/')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    # ── Writable nested serializer ─────────────────────────────────
    def test_v2_creates_nested_category(self):
        res = self.client.post('/api/v2/products/', {
            'name': 'New Lamp', 'sku': 'LGT-9', 'price': '40.00', 'stock': 3,
            'category': {'name': 'Lighting', 'tagline': 'Bright.'},
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['category']['name'], 'Lighting')
        self.assertTrue(Category.objects.filter(name='Lighting').exists())

    def test_v2_reuses_existing_category(self):
        before = Category.objects.count()
        self.client.post('/api/v2/products/', {
            'name': 'More Audio', 'sku': 'AUD-2', 'price': '10.00', 'stock': 1,
            'category': {'name': 'Audio'},
        }, format='json')
        self.assertEqual(Category.objects.count(), before)  # no duplicate

    # ── File upload + post_save signal ─────────────────────────────
    def test_upload_image_generates_thumbnail(self):
        res = self.client.post(
            f'/api/v2/products/{self.p.id}/upload_image/',
            {'image': png_upload()},
            format='multipart')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data['image'])
        self.assertTrue(res.data['thumbnail'])  # created by the signal
        self.p.refresh_from_db()
        self.assertTrue(self.p.thumbnail.name)

    # ── Custom exception handler ───────────────────────────────────
    def test_error_envelope_for_404(self):
        res = self.client.get('/api/v2/products/99999/')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn('error', res.data)
        self.assertEqual(res.data['error']['status'], 404)
        self.assertEqual(res.data['error']['type'], 'Http404')

    def test_error_envelope_for_validation(self):
        res = self.client.post('/api/v2/products/', {
            'name': 'Dup', 'sku': 'AUD-1',  # duplicate SKU
            'price': '1.00', 'stock': 1, 'category': {'name': 'Audio'},
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('fields', res.data['error'])
        self.assertIn('sku', res.data['error']['fields'])
