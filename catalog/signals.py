"""Django signals — the 'do something automatically' story.

  • `post_save`  on Product → if it has an image but no (matching) thumbnail,
    generate one with Pillow. This is decoupled from the view: upload via the
    API, the admin, a shell script — the thumbnail always appears.
  • `pre_delete` on Product → delete the image/thumbnail files from disk so
    orphans don't pile up.

Registered in `apps.py`'s `ready()`.
"""
from io import BytesIO

from django.core.files.base import ContentFile
from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver
from PIL import Image

from .models import Product

THUMB_SIZE = (400, 400)

# Guard against the signal re-triggering itself: generating a thumbnail calls
# Product.save(), which would fire post_save again.
_generating = set()


@receiver(post_save, sender=Product)
def make_thumbnail(sender, instance, **kwargs):
    if instance.pk in _generating:
        return
    if not instance.image:
        return
    # Skip if a thumbnail already exists for the current image.
    expected = _thumb_name(instance.image.name)
    if instance.thumbnail and instance.thumbnail.name.endswith(expected):
        return

    try:
        instance.image.open()
        img = Image.open(instance.image)
        img = img.convert('RGB')
        img.thumbnail(THUMB_SIZE)
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=82)
    except Exception:
        return  # a bad upload shouldn't 500 the whole request

    _generating.add(instance.pk)
    try:
        instance.thumbnail.save(expected, ContentFile(buffer.getvalue()), save=False)
        instance.save(update_fields=['thumbnail', 'updated'])
    finally:
        _generating.discard(instance.pk)


@receiver(pre_delete, sender=Product)
def cleanup_files(sender, instance, **kwargs):
    for field in (instance.image, instance.thumbnail):
        if field:
            field.delete(save=False)


def _thumb_name(image_name):
    """products/foo.png → thumb_foo.jpg"""
    stem = image_name.rsplit('/', 1)[-1].rsplit('.', 1)[0]
    return f'thumb_{stem}.jpg'
