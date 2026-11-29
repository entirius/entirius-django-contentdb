# Changelog

## 5.3.4 — 2026-11-29

### Fixed

- v1 admin API: PATCH follows the update permission of the content type, so an editor with an update grant can
  PATCH a draft. An action the content-type permission does not know answers 403 (it answered 500 before).
- v1 admin API: PATCH on a draft keeps the fields it does not send (it answered 500 for a body without every field);
  PUT works as before.

## 5.3.3 — 2026-11-18

### Security

- Require `Pillow>=13.0.0` (fixes known Pillow CVEs; Pillow 13 requires Python 3.11+).

### Fixed

- `ImageManager.resize_fill_crop` uses `Image.Resampling.LANCZOS` instead of `Image.ANTIALIAS`, removed in Pillow 10
  (the same filter).
- `ImageManager.resize_fill_crop` crops and pads an image that is larger than the target in one dimension and
  smaller in the other (it called a non-existent `Image.pad` and raised `AttributeError`).

## 5.3.2 — 2026-11-11

### Fixed

- Sanitiser: a phone link (`href="tel:..."`) in page HTML is kept. Before, `tel` was not among the allowed link
  schemes (`http`, `https`, `mailto`), so the link lost its `href` on save. Images still take `http` and `https` only.

## 5.3.1 — 2026-11-04

### Fixed

- `standard_exception_handler` (the v1 envelope, a service's `v1_handler`) keeps the headers DRF's handler sets: a 401
  carries `WWW-Authenticate` again (the first authenticator's `authenticate_header`) and a 429 from
  `Throttled(wait=...)` carries `Retry-After` (whole seconds, rounded up; DRF sets none for a wait of 0). Before, the
  envelope was a new response without them. Status codes stay DRF's, including the 403 it answers when the first
  authenticator has no `authenticate_header`.
- `standard_exception_handler`: Django's `Http404` (raised by `get_object()` / `get_object_or_404` on a missing row)
  answers 404 `NOT_FOUND` and Django's `PermissionDenied` 403 `FORBIDDEN`, with DRF's generic detail ("Not found.")
  rather than the Django message; before, the handler called `get_codes()` on them and crashed, so every v1 retrieve
  of a missing row was a 500.

## 5.3.0 — 2026-10-27

- Enrichment: a `document` proposal with a staged picture carries its cover (`cover: {alt, file_name}`): Apply adds it
  to the gallery (tag `ai`), puts it in the blog tile (`extension.images_set`, desktop and mobile) and sets
  `meta.og_image`; undo deletes the image with the draft. `article_converter.build_payload(cover=...)`.
- Enrichment: gallery images are subjects of the adapter (`image:<uid>`) — the source picture of the AI image kind
  (`list_pictures`, `picture`, `subject_labels`, a named `build_context`) and the target of its results: Apply adds a
  new image tagged `ai` ("<original> · packshot", linked to the original in `meta.source_image`) or replaces the
  original's file (`apply_modes`); undo deletes the added image or restores the old file. No video (the gallery
  stores images only). See `docs/enrichment-adapter.md` § Gallery images.
- Fix: `optimize_image` saved the thumbnail from a raw file object and failed (logged, no thumbnail); it now wraps it
  in a Django `File`, so uploads get their optimised thumbnail again.
- Enrichment adapter (`services/enrichment_adapter.py`, registered by the host as
  `ENRICHMENT_ADAPTERS["contentdb"]`): the enrichment bus reads and writes draft fields by path (`name`, `meta.*`,
  `extension.*`, section and tile texts) and content-type attributes (select, multiselect, text), with merge writes,
  sanitising and an `ActivityLog` row as the reviewer. A `document` proposal creates an unpublished blog-post draft
  from article markdown (a port of the article converter) and returns its uid; undo deletes it while never
  published nor edited. Text writes take strings only and an unknown `filter` key raises `ValueError`. New setting `CONTENTDB_ENRICHMENT_DOCUMENT_TYPE` (default `blog-post`). See `docs/enrichment-adapter.md`.

## 5.2.0 — 2026-10-12

- Access: the module declares its own access areas on its AppConfig and its admin views (copied from the
  entirius-django-access defaults; behaviour unchanged).

### Security

- The router roots of the v1 public and admin APIs (an index of route names) declare `authentication_classes = []`
  and `AllowAny`. They inherited the service default, so under DRF's defaults (session and Basic) the root answered
  differently for a right and a wrong password sent as `Authorization: Basic`. The admin root carries the access area
  `content.pages` itself (it was mapped by an access default for the framework's root view), so under the access gate
  it answers as before. The views behind both roots are unchanged.

- Page HTML is sanitised on write. Creating a draft, updating it and publishing it pass `content` and `extension`
  through an allowlist (`services/content_service.py`): every string of the JSON that carries markup keeps only the
  tags, attributes, URL schemes (`http`, `https`, `mailto`; images `http`, `https`) and style properties the CMS
  editor writes; `script` and `style` elements go with their content, event handlers and `javascript:` / `data:`
  URLs are dropped. Before, rich-text props were stored as sent and rendered as HTML by the CMS and the storefront,
  so an account allowed to save content could store a script. Content stored earlier is not rewritten: it is
  sanitised the next time it is saved or published.

## 5.1.0 — 2026-08-11

- v1 Admin API authenticates with `JWTAuthentication` (djangorestframework-simplejwt)
  instead of the `DjangoAuth` class, which delegated to
  `django.contrib.auth.authenticate()` and therefore depended on the deploying
  service listing a JWT-reading backend in `AUTHENTICATION_BACKENDS`. That
  requirement was undocumented and unenforceable — a service adopting contentdb
  without it got HTTP 401 on every admin request. v1 now matches v2, and the
  module no longer has a hidden dependency on `entirius-django-accounts`.
- Removed `DjangoAuth` from `django_contentdb.utils`. Deployments that relied on
  a custom `AUTHENTICATION_BACKENDS` entry to authenticate v1 admin requests must
  issue simplejwt tokens instead.
- Authenticating on the v1 Admin API no longer requires the user to be a
  storefront customer (`UserExtensionProxy.is_customer`), a condition the old
  backend imposed. Authorization is unchanged: `IsAdminUser | ContentTypePermission`.

## 5.0.1 — 2026-08-06

- Restore case-insensitive language filtering.

## 5.0.0 — 2026-07-11

- Initial public release: CMS content storage — draft/published snapshot
  model, routes, layouts, navigation, image library with configurable
  thumbnails, authors, blog categories, and channel-based content filtering
  synced from PIM.
- v2 Admin API (Pydantic schemas, OpenAPI docs, JWT + IsAdminUser) and
  read-only Public API.
- Public blog-post detail returns `prev`/`next` neighbour links for SSR
  navigation without extra round-trips.
- `Content.delete()` / `Route.delete()` validation errors surface as
  HTTP 400 instead of HTTP 500.
- Migrations squashed into a single initial migration for the Entirius epoch.
