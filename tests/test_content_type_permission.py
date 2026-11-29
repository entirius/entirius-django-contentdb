# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""`ContentTypePermission`: PATCH follows the update grant, an unmapped action is refused."""

from types import SimpleNamespace

import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from django_contentdb.enums import Action
from django_contentdb.models import ContentTypePermission as ContentTypePermissionModel
from django_contentdb.permissions import ContentTypePermission


def bearer(user) -> str:
    return f"Bearer {RefreshToken.for_user(user).access_token}"


def draft_url(draft) -> str:
    return f"/api-admin/contentdb/v1/content/{draft.content_type.slug}/{draft.content.uid}/"


def draft_body(name: str) -> dict:
    """The full draft body the CMS sends."""
    return {
        "name": name,
        "language": "EN",
        "routes": [],
        "attributes": {},
        "meta": {},
        "content": {},
        "extension": None,
    }


def grant(user, content_type, action: Action) -> None:
    ContentTypePermissionModel.objects.create(action=action, content_type=content_type).user.add(user)


@pytest.mark.django_db
def test_patch_without_grant_is_forbidden(api_client, regular_user, blog_draft):
    response = api_client.patch(
        draft_url(blog_draft), draft_body("Renamed"), format="json", HTTP_AUTHORIZATION=bearer(regular_user)
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_patch_with_update_grant_is_allowed(api_client, regular_user, blog_draft):
    grant(regular_user, blog_draft.content_type, Action.UPDATE)

    response = api_client.patch(
        draft_url(blog_draft), draft_body("Renamed"), format="json", HTTP_AUTHORIZATION=bearer(regular_user)
    )

    assert response.status_code == 200, response.content
    blog_draft.refresh_from_db()
    assert blog_draft.name == "Renamed"


@pytest.mark.django_db
def test_unknown_action_is_refused(regular_user, blog_draft):
    grant(regular_user, blog_draft.content_type, Action.UPDATE)
    request = SimpleNamespace(user=regular_user)
    view = SimpleNamespace(action="not_mapped", kwargs={"content_type": blog_draft.content_type.slug})

    assert ContentTypePermission().has_permission(request, view) is False
