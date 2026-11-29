# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""v1 admin draft update: PATCH keeps every field it does not send, PUT replaces the draft as before."""

import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from django_contentdb.models import AccessRights


def bearer(user) -> str:
    return f"Bearer {RefreshToken.for_user(user).access_token}"


def draft_url(draft) -> str:
    return f"/api-admin/contentdb/v1/content/{draft.content_type.slug}/{draft.content.uid}/"


@pytest.fixture
def stored_draft(blog_draft, blog_setup):
    """The blog draft with an access right and an attribute value, so a PATCH has more to keep."""
    blog_draft.access_rights.add(AccessRights.objects.create(access_level="1"))
    blog_draft.content.attributes.add(blog_setup.attributes["topic"].values.get(value_txt="news"))
    return blog_draft


@pytest.mark.django_db
def test_patch_with_one_field_changes_only_that_field(api_client, admin_user, stored_draft):
    content = stored_draft.content
    before = (content.content, content.meta, content.extension, list(content.attributes.all()))

    response = api_client.patch(
        draft_url(stored_draft), {"name": "Renamed"}, format="json", HTTP_AUTHORIZATION=bearer(admin_user)
    )

    assert response.status_code == 200, response.content
    stored_draft.refresh_from_db()
    content.refresh_from_db()
    assert stored_draft.name == "Renamed"
    assert (content.content, content.meta, content.extension, list(content.attributes.all())) == before
    assert stored_draft.language.iso2 == "EN"
    assert [route.url for route in stored_draft.routes.all()] == ["first-post"]
    assert [right.access_level for right in stored_draft.access_rights.all()] == [1]
    assert [channel.idx for channel in stored_draft.channels.all()] == ["web"]


@pytest.mark.django_db
def test_patch_with_meta_only_keeps_the_name(api_client, admin_user, stored_draft):
    response = api_client.patch(
        draft_url(stored_draft), {"meta": {"title": "New title"}}, format="json", HTTP_AUTHORIZATION=bearer(admin_user)
    )

    assert response.status_code == 200, response.content
    stored_draft.refresh_from_db()
    stored_draft.content.refresh_from_db()
    assert stored_draft.content.meta == {"title": "New title"}
    assert stored_draft.name == "First post"


@pytest.mark.django_db
def test_put_with_the_full_body_replaces_the_draft(api_client, admin_user, stored_draft):
    body = {
        "name": "Replaced",
        "language": "EN",
        "routes": ["replaced-post"],
        "attributes": {},
        "meta": {"title": "Replaced title"},
        "content": {},
        "extension": None,
    }

    response = api_client.put(draft_url(stored_draft), body, format="json", HTTP_AUTHORIZATION=bearer(admin_user))

    assert response.status_code == 200, response.content
    stored_draft.refresh_from_db()
    content = stored_draft.content
    content.refresh_from_db()
    assert stored_draft.name == "Replaced"
    assert (content.content, content.meta, content.extension) == ({}, {"title": "Replaced title"}, None)
    assert [route.url for route in stored_draft.routes.all()] == ["replaced-post"]
    assert content.attributes.count() == 0
    assert stored_draft.access_rights.count() == 0  # PUT without access_rights clears them, as before
