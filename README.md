# Day 14 · Versioned Product Catalog API 🗂️

**DRF Advanced — Versioning, Signals & File Uploads.** One product catalog,
served at **two API versions** from a single ViewSet. `v1` returns flat,
frozen JSON; `v2` adds a **nested, writable category**, **image uploads** whose
**thumbnails are generated automatically by a `post_save` signal**, and
HATEOAS-style hyperlinks — all behind a **custom exception handler** that gives
every error one consistent shape. On top sits **The Showroom**, a flat cool-toned
front end with a live v1/v2 switch and a raw-JSON inspector.

> Phase 2 · Intermediate — the day you learn to *evolve* an API without breaking
> the clients that already depend on it.

## What this project demonstrates (the Day 14 checklist)

| Concept | Where to look |
|---------|---------------|
| **URLPathVersioning** — `/api/v1/…` vs `/api/v2/…`, `request.version` | [`config/settings.py`](config/settings.py), [`config/urls.py`](config/urls.py) |
| Version-aware routing in the view (`get_serializer_class`) | [`catalog/views.py`](catalog/views.py) |
| **Writable nested serializer** — create/update a nested category | [`catalog/serializers.py`](catalog/serializers.py) |
| **HyperlinkedModelSerializer** / `HyperlinkedIdentityField` (HATEOAS) | `catalog/serializers.py` |
| **MultiPartParser** — image upload `@action` | `catalog/views.py`, `config/settings.py` |
| **Django signals** — `post_save` → thumbnail, `pre_delete` → file cleanup | [`catalog/signals.py`](catalog/signals.py), [`catalog/apps.py`](catalog/apps.py) |
| **Custom exception handler** — one error envelope for everything | [`catalog/exceptions.py`](catalog/exceptions.py) |
| Content negotiation — JSON + BrowsableAPIRenderer | `config/settings.py` |

## Why versioning matters (the whole point)

Once a mobile app ships, its JSON parsing is frozen in the users' pockets. Rename
one field and you break every install that hasn't updated. **Versioning is how
you add features without touching the old contract:** `v1` keeps returning
exactly what it always did; new behaviour lands in `v2`. Same database, same
ViewSet — the version segment in the URL just picks a different serializer:

```python
def get_serializer_class(self):
    if self.request.version == 'v2':
        return ProductV2Serializer   # nested, images, links
    return ProductV1Serializer       # flat, frozen
```

### v1 vs v2, same product

```jsonc
// GET /api/v1/products/26/           ← flat & frozen
{ "id": 26, "name": "Cable Organiser Pouch", "sku": "BAG-POU-02",
  "category": "Bags", "price": "22.00", "stock": 240, "in_stock": true }

// GET /api/v2/products/26/           ← nested + hyperlinked + images
{ "url": "http://…/api/v2/products/26/", "id": 26, "name": "…", "sku": "…",
  "category": { "url": "http://…/api/v2/categories/9/", "name": "Bags", … },
  "price": "22.00", "image": "http://…/media/products/bag-pou-02.png",
  "thumbnail": "http://…/media/products/thumbs/thumb_bag-pou-02.jpg", … }
```

## Signals — thumbnails without touching the view

Uploading an image never calls a "make thumbnail" function directly. Instead a
`post_save` receiver watches every `Product` save and generates the thumbnail
with Pillow — so it fires whether the image came from the API, the admin, or a
shell script. A `pre_delete` receiver cleans the files off disk.

```python
@receiver(post_save, sender=Product)
def make_thumbnail(sender, instance, **kwargs):
    ...  # Pillow: open → thumbnail(400×400) → save to instance.thumbnail
```

*(A module-level guard stops the thumbnail's own save from re-triggering the
signal.)*

## Consistent errors

`catalog/exceptions.custom_exception_handler` normalises every DRF error:

```jsonc
// 400
{ "error": { "status": 400, "type": "ValidationError",
             "message": "The request could not be validated.",
             "version": "v2", "fields": { "sku": ["product with this SKU already exists."] } } }
// 404
{ "error": { "status": 404, "type": "Http404",
             "message": "That resource was not found.", "version": "v2" } }
```

## Endpoints

| Method(s) | URL | Notes |
|-----------|-----|-------|
| `GET` `POST` | `/api/{v1,v2}/products/` | list (`?category=<slug>`) · create |
| `GET` `PUT` `PATCH` `DELETE` | `/api/{v1,v2}/products/<id>/` | v1 flat · v2 nested/hyperlinked |
| `POST` | `/api/v2/products/<id>/upload_image/` | multipart image → auto thumbnail |
| `GET` `POST` | `/api/{v1,v2}/categories/` | HyperlinkedModelSerializer |
| `GET` | `/api/{v1,v2}/` | DefaultRouter browsable root |

## The front end — "The Showroom"

A server-rendered shell + vanilla-JS client (no framework, no build step):

- the **v1/v2 switch** in the header re-fetches the whole grid — in v1 the product
  images literally disappear (that field doesn't exist in the v1 contract);
- clicking a card opens a **JSON inspector** showing the raw response for the
  chosen version, so you can watch the shape change live;
- in v2 the inspector gains an **image upload** box — drop a file and the
  response comes back with a signal-generated `thumbnail` URL.

The theme is a flat, cool **"showroom"** — off-white canvas, one cobalt accent,
an ochre-v1 / cobalt-v2 colour pair, hairline borders. **No gradients, no glow.**
(Day 12 was warm paper, Day 13 a dark vault; this is the bright showroom.)

## Run it

```bash
cd Day_14_Versioned_Catalog_API

# 1. virtual environment
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # macOS/Linux

# 2. dependencies (Django + DRF + Pillow)
pip install -r requirements.txt

# 3. database + demo data (generates product images + thumbnails)
python manage.py migrate
python manage.py seed_catalog     # 4 categories, 10 products

# 4. run
python manage.py runserver
```

- The Showroom UI → <http://127.0.0.1:8000/>
- v1 API → <http://127.0.0.1:8000/api/v1/products/>
- v2 API → <http://127.0.0.1:8000/api/v2/products/>
- Admin → <http://127.0.0.1:8000/admin/> (after `createsuperuser`)

### Tests

```bash
python manage.py test
```

9 tests cover: the v1 flat vs v2 nested/hyperlinked shapes, `request.version`
in the error envelope, an unknown version → 404, writable-nested category
create + reuse, image upload firing the thumbnail signal, and the custom
exception handler for both 404 and validation errors.

## Project layout

```
config/               settings (versioning + parsers + exception handler), urls (/<version>/)
catalog/
  models.py           Category, Product (image + auto thumbnail fields)
  serializers.py      ProductV1 (flat) · ProductV2 (nested/hyperlinked) · Category
  views.py            one ViewSet, version-switched serializer + upload_image action
  signals.py          post_save → Pillow thumbnail · pre_delete → file cleanup
  exceptions.py       custom_exception_handler — one error envelope
  api_urls.py         router, mounted once per version
  frontend_urls.py    the single "/" route
  tests.py            9 versioning / nested / upload / error tests
  templates/catalog/  index.html  (The Showroom shell)
  static/catalog/     app.css (flat cool theme) · app.js (version switch + inspector)
  management/commands/seed_catalog.py   (Pillow-generated flat product images)
```

---
*Part of the [50-Day Django × Data Science Roadmap](../roadmap.html) · Day 14 —
DRF Advanced: Versioning, Signals & File Uploads.*
