"""Seed the catalog with categories and products, each with a generated image.

Run: `python manage.py seed_catalog`  (add --fresh to wipe first).

Images are drawn on the fly with Pillow — flat colour blocks with the product
initials, no gradients — so every product has a real `image`, and the
`post_save` signal produces a real `thumbnail` for the screenshots.
"""
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont

from catalog.models import Category, Product

# (name, tagline, flat colour, [products])  — colours are muted, flat, no gradient.
CATALOG = {
    'Audio': ('Sound, considered.', (43, 91, 132), [
        ('Orbit Wireless Headphones', 'AUD-ORB-01', 199.00, 34,
         'Over-ear, 40-hour battery, adaptive noise cancelling.'),
        ('Pebble Earbuds', 'AUD-PEB-02', 89.00, 120,
         'Pocket-size true-wireless buds with a flat, honest sound.'),
        ('Studio Monitor Speaker', 'AUD-MON-03', 149.00, 0,
         'A near-field monitor for small rooms and honest mixes.'),
    ]),
    'Desk': ('The surface you work on.', (54, 122, 106), [
        ('Walnut Desk Shelf', 'DSK-SHF-01', 64.00, 58,
         'A raised shelf that lifts your monitor and frees the desk.'),
        ('Aluminium Laptop Stand', 'DSK-STD-02', 39.00, 210,
         'Folds flat, holds firm, runs cool.'),
        ('Felt Desk Mat', 'DSK-MAT-03', 29.00, 175,
         'A large merino-felt mat — quiet under a keyboard.'),
    ]),
    'Lighting': ('Light with intent.', (176, 122, 46), [
        ('Arc Task Lamp', 'LGT-ARC-01', 119.00, 41,
         'A weighted task lamp with a wide, flicker-free beam.'),
        ('Clip Reading Light', 'LGT-CLP-02', 24.00, 300,
         'A rechargeable clip light for books and late edits.'),
    ]),
    'Bags': ('Carry it well.', (122, 74, 120), [
        ('Everyday Backpack 20L', 'BAG-EDC-01', 145.00, 63,
         'Weatherproof, laptop-safe, built to disappear on your back.'),
        ('Cable Organiser Pouch', 'BAG-POU-02', 22.00, 240,
         'A slim pouch that ends the tangle of chargers.'),
    ]),
}


def make_image(text, color):
    """Draw a flat colour tile with centred initials — returns PNG bytes."""
    img = Image.new('RGB', (800, 800), color)
    draw = ImageDraw.Draw(img)
    initials = ''.join(w[0] for w in text.split()[:2]).upper()
    try:
        font = ImageFont.truetype('arial.ttf', 300)
    except OSError:
        font = ImageFont.load_default()
    box = draw.textbbox((0, 0), initials, font=font)
    w, h = box[2] - box[0], box[3] - box[1]
    draw.text(((800 - w) / 2 - box[0], (800 - h) / 2 - box[1]),
              initials, fill=(255, 255, 255), font=font)
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


class Command(BaseCommand):
    help = 'Populate the catalog with categories, products and images.'

    def add_arguments(self, parser):
        parser.add_argument('--fresh', action='store_true',
                            help='Delete existing catalog first.')

    def handle(self, *args, **options):
        if options['fresh']:
            Product.objects.all().delete()
            Category.objects.all().delete()
            self.stdout.write(self.style.WARNING('Cleared catalog.'))

        made = 0
        for cat_name, (tagline, color, products) in CATALOG.items():
            category, _ = Category.objects.get_or_create(
                name=cat_name, defaults={'tagline': tagline})
            for name, sku, price, stock, desc in products:
                if Product.objects.filter(sku=sku).exists():
                    continue
                product = Product(
                    name=name, sku=sku, category=category, price=price,
                    stock=stock, description=desc)
                # Attaching the image triggers the post_save thumbnail signal.
                product.image.save(
                    f'{sku.lower()}.png',
                    ContentFile(make_image(name, color)), save=True)
                made += 1

        self.stdout.write(self.style.SUCCESS(
            f'Catalog ready — {Category.objects.count()} categories, '
            f'{Product.objects.count()} products ({made} new). '
            f'Thumbnails: {Product.objects.exclude(thumbnail="").count()}.'))
