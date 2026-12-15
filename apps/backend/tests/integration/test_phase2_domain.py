"""Phase 2 domain foundation: catalogue, producers, production (API level)."""

import uuid

import pytest
from django.core import mail

from tests.conftest import extract_token_from_outbox

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _locmem_email(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    mail.outbox = []


def _owner(api_client, make_user, email="owner@example.test", org_name="Alpha Traders"):
    user = make_user(email=email, verified=True)
    api_client.force_authenticate(user=user)
    org_id = api_client.post("/api/v1/organisations", {"name": org_name}, format="json").json()[
        "id"
    ]
    _switch(api_client, org_id)
    return user, org_id


def _switch(api_client, organisation_id):
    switched = api_client.post(
        "/api/v1/me/switch-organisation",
        {"organisation_id": organisation_id},
        format="json",
    )
    assert switched.status_code == 200, switched.content


def _invite_and_accept(api_client, make_user, organisation_id, email, system_key=None):
    """Invite ``email`` (optionally with a system role) and accept as that user.

    Assumes the client is currently authenticated as an organisation owner
    able to invite. Leaves the client authenticated as the new member with
    ``organisation_id`` as the active organisation in the session.
    """
    payload = {"email": email}
    if system_key is not None:
        roles = api_client.get(f"/api/v1/organisations/{organisation_id}/roles").json()
        payload["role_id"] = next(r for r in roles if r["system_key"] == system_key)["id"]
    index = len(mail.outbox)
    invited = api_client.post(
        f"/api/v1/organisations/{organisation_id}/invitations", payload, format="json"
    )
    assert invited.status_code == 201, invited.content
    token = extract_token_from_outbox(index)
    user = make_user(email=email, verified=True)
    api_client.force_authenticate(user=user)
    accepted = api_client.post("/api/v1/invitations/accept", {"token": token}, format="json")
    assert accepted.status_code == 201, accepted.content
    _switch(api_client, organisation_id)
    return user


def _maize_id(api_client):
    items = api_client.get("/api/v1/catalogue/commodities").json()
    return next(i for i in items if i["code"] == "MAIZE")["id"]


def _kg_id(api_client):
    items = api_client.get("/api/v1/catalogue/units").json()
    return next(i for i in items if i["code"] == "kg")["id"]


def test_catalogue_seeded_and_requires_membership(api_client, make_user):
    _owner(api_client, make_user)
    categories = api_client.get("/api/v1/catalogue/categories")
    assert categories.status_code == 200
    assert len(categories.json()) >= 5

    commodities = api_client.get("/api/v1/catalogue/commodities").json()
    assert len(commodities) >= 10
    assert {"MAIZE", "SOYBEANS", "CASSAVA"} <= {c["code"] for c in commodities}
    assert all(c["category_name"] for c in commodities)

    maize = api_client.get(f"/api/v1/catalogue/commodities/{_maize_id(api_client)}")
    assert maize.status_code == 200
    assert {a["code"] for a in maize.json()["quality_attributes"]} >= {"MOISTURE_PCT"}

    assert len(api_client.get("/api/v1/catalogue/units").json()) >= 5
    assert {g["code"] for g in api_client.get("/api/v1/catalogue/grades").json()} >= {"A", "B"}
    assert api_client.get("/api/v1/catalogue/quality-attributes").status_code == 200

    # Authenticated but organisation-less user is denied the catalogue.
    outsider = make_user(email="loner@example.test", verified=True)
    api_client.force_authenticate(user=outsider)
    assert api_client.get("/api/v1/catalogue/commodities").status_code == 403


def test_catalogue_search_and_category_filter(api_client, make_user):
    _owner(api_client, make_user)
    found = api_client.get("/api/v1/catalogue/commodities?search=maiz").json()
    assert [c["code"] for c in found] == ["MAIZE"]
    categories = api_client.get("/api/v1/catalogue/categories").json()
    legumes = next(c for c in categories if c["slug"] == "legumes")
    filtered = api_client.get(f"/api/v1/catalogue/commodities?category_id={legumes['id']}").json()
    assert filtered and all(c["category_id"] == legumes["id"] for c in filtered)


def test_producer_lifecycle_links_locations_and_production(api_client, make_user):
    _owner(api_client, make_user)
    # Recover org id via me endpoints (owner helper dropped it intentionally).
    org_id = api_client.get("/api/v1/me/organisations").json()[0]["id"]
    maize_id, kg_id = _maize_id(api_client), _kg_id(api_client)

    created = api_client.post(
        f"/api/v1/organisations/{org_id}/producers",
        {
            "kind": "producer",
            "display_name": "Synthetic Farmer One",
            "contact_person": "Synthetic Contact",
            "phone": "+265 999 000 000",
            "region": "Central",
            "district": "Lilongwe",
        },
        format="json",
    )
    assert created.status_code == 201, created.content
    producer = created.json()
    assert producer["is_public_profile"] is False  # private by default
    pid = producer["id"]

    linked = api_client.post(
        f"/api/v1/organisations/{org_id}/producers/{pid}/commodities",
        {"commodity_id": maize_id, "is_primary": True},
        format="json",
    )
    assert linked.status_code == 201
    duplicate = api_client.post(
        f"/api/v1/organisations/{org_id}/producers/{pid}/commodities",
        {"commodity_id": maize_id},
        format="json",
    )
    assert duplicate.status_code == 400

    location = api_client.post(
        f"/api/v1/organisations/{org_id}/producers/{pid}/locations",
        {"name": "North Field", "region": "Central", "size_hectares": "2.5"},
        format="json",
    )
    assert location.status_code == 201
    location_id = location.json()["id"]

    record = api_client.post(
        f"/api/v1/organisations/{org_id}/production-records",
        {
            "producer_id": pid,
            "commodity_id": maize_id,
            "location_id": location_id,
            "season": "2026/27",
            "estimated_quantity": "1500",
            "unit_id": kg_id,
            "planted_area_hectares": "2.5",
        },
        format="json",
    )
    assert record.status_code == 201, record.content
    assert record.json()["commodity_name"] == "Maize"

    listed = api_client.get(f"/api/v1/organisations/{org_id}/producers").json()
    assert len(listed) == 1 and listed[0]["commodities"][0]["commodity_code"] == "MAIZE"

    records = api_client.get(
        f"/api/v1/organisations/{org_id}/production-records?producer_id={pid}"
    ).json()
    assert len(records) == 1

    audit = api_client.get(f"/api/v1/organisations/{org_id}/audit").json()
    actions = {e["action"] for e in audit}
    assert {"producer.created", "producer.commodity_linked", "production.created"} <= actions


def test_production_record_rejects_foreign_location_and_bad_dates(api_client, make_user):
    _owner(api_client, make_user)
    org_id = api_client.get("/api/v1/me/organisations").json()[0]["id"]
    maize_id, kg_id = _maize_id(api_client), _kg_id(api_client)

    def make_producer(name):
        return api_client.post(
            f"/api/v1/organisations/{org_id}/producers",
            {"display_name": name},
            format="json",
        ).json()["id"]

    first, second = make_producer("Farmer A"), make_producer("Farmer B")
    loc = api_client.post(
        f"/api/v1/organisations/{org_id}/producers/{first}/locations",
        {"name": "Field 1"},
        format="json",
    ).json()["id"]

    foreign = api_client.post(
        f"/api/v1/organisations/{org_id}/production-records",
        {
            "producer_id": second,
            "commodity_id": maize_id,
            "location_id": loc,
            "season": "2026/27",
            "estimated_quantity": "10",
            "unit_id": kg_id,
        },
        format="json",
    )
    assert foreign.status_code == 400

    bad_dates = api_client.post(
        f"/api/v1/organisations/{org_id}/production-records",
        {
            "producer_id": first,
            "commodity_id": maize_id,
            "season": "2026/27",
            "estimated_quantity": "10",
            "unit_id": kg_id,
            "planting_date": "2026-12-01",
            "expected_harvest_date": "2026-11-01",
        },
        format="json",
    )
    assert bad_dates.status_code == 400

    unknown = api_client.post(
        f"/api/v1/organisations/{org_id}/production-records",
        {
            "producer_id": first,
            "commodity_id": str(uuid.uuid4()),
            "season": "2026/27",
            "estimated_quantity": "10",
            "unit_id": kg_id,
        },
        format="json",
    )
    assert unknown.status_code == 400


def test_cross_tenant_producer_access_denied(api_client, make_user):
    _, org_a = _owner(api_client, make_user, "a@example.test", "Org A")
    producer = api_client.post(
        f"/api/v1/organisations/{org_a}/producers",
        {"display_name": "Private Farmer"},
        format="json",
    ).json()

    other = make_user(email="b@example.test", verified=True)
    api_client.force_authenticate(user=other)
    org_b = api_client.post("/api/v1/organisations", {"name": "Org B"}, format="json").json()["id"]
    _switch(api_client, org_b)

    assert api_client.get(f"/api/v1/organisations/{org_a}/producers").status_code == 403
    assert (
        api_client.get(f"/api/v1/organisations/{org_a}/producers/{producer['id']}").status_code
        == 403
    )
    # Guessed producer id inside own org is a 404, not a leak.
    assert (
        api_client.get(f"/api/v1/organisations/{org_b}/producers/{producer['id']}").status_code
        == 404
    )
    # Cannot attach the other tenant's producer to own production records.
    attempt = api_client.post(
        f"/api/v1/organisations/{org_b}/production-records",
        {
            "producer_id": producer["id"],
            "commodity_id": _maize_id(api_client),
            "season": "2026/27",
            "estimated_quantity": "5",
            "unit_id": _kg_id(api_client),
        },
        format="json",
    )
    assert attempt.status_code == 400


def test_general_member_can_view_but_not_manage_producers(api_client, make_user):
    owner, org_id = _owner(api_client, make_user, "boss2@example.test", "RBAC Org 2")
    api_client.post(
        f"/api/v1/organisations/{org_id}/invitations",
        {"email": "member2@example.test"},
        format="json",
    )
    token = extract_token_from_outbox(0)
    member = make_user(email="member2@example.test", verified=True)
    api_client.force_authenticate(user=member)
    accepted = api_client.post("/api/v1/invitations/accept", {"token": token}, format="json")
    assert accepted.status_code == 201
    _switch(api_client, org_id)

    assert api_client.get(f"/api/v1/organisations/{org_id}/producers").status_code == 200
    assert api_client.get("/api/v1/catalogue/commodities").status_code == 200
    denied = api_client.post(
        f"/api/v1/organisations/{org_id}/producers",
        {"display_name": "Should Fail"},
        format="json",
    )
    assert denied.status_code == 403


def test_archive_producer_removes_public_flag_and_hides_from_default_list(api_client, make_user):
    _, org_id = _owner(api_client, make_user, "arch@example.test", "Archive Org")
    pid = api_client.post(
        f"/api/v1/organisations/{org_id}/producers",
        {"display_name": "To Archive", "is_public_profile": True},
        format="json",
    ).json()["id"]
    archived = api_client.delete(f"/api/v1/organisations/{org_id}/producers/{pid}")
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"
    assert archived.json()["is_public_profile"] is False
    active = api_client.get(f"/api/v1/organisations/{org_id}/producers?status=active").json()
    assert active == []


def test_patch_archive_clears_public_profile(api_client, make_user):
    _, org_id = _owner(api_client, make_user, "patcharch@example.test", "Patch Archive Org")
    pid = api_client.post(
        f"/api/v1/organisations/{org_id}/producers",
        {"display_name": "Public Then Patched", "is_public_profile": True},
        format="json",
    ).json()["id"]
    patched = api_client.patch(
        f"/api/v1/organisations/{org_id}/producers/{pid}",
        {"status": "archived"},
        format="json",
    )
    assert patched.status_code == 200, patched.content
    assert patched.json()["status"] == "archived"
    assert patched.json()["is_public_profile"] is False


def test_catalogue_view_permission_enforced_against_active_organisation(
    api_client, make_user
):
    owner, org_id = _owner(
        api_client, make_user, "catboss@example.test", "Catalogue RBAC Org"
    )

    # General member holds catalogue.view -> allowed.
    _invite_and_accept(
        api_client, make_user, org_id, "catmember@example.test", "general_member"
    )
    assert api_client.get("/api/v1/catalogue/commodities").status_code == 200
    assert api_client.get("/api/v1/catalogue/categories").status_code == 200

    # Finance officer lacks catalogue.view -> denied on every catalogue endpoint.
    api_client.force_authenticate(user=owner)
    _switch(api_client, org_id)
    _invite_and_accept(
        api_client, make_user, org_id, "catfinance@example.test", "finance_officer"
    )
    assert api_client.get("/api/v1/catalogue/commodities").status_code == 403
    assert api_client.get("/api/v1/catalogue/categories").status_code == 403
    assert api_client.get("/api/v1/catalogue/units").status_code == 403
    assert api_client.get("/api/v1/catalogue/grades").status_code == 403
    assert api_client.get("/api/v1/catalogue/quality-attributes").status_code == 403

    # Logistics officer lacks catalogue.view -> denied.
    api_client.force_authenticate(user=owner)
    _switch(api_client, org_id)
    _invite_and_accept(
        api_client, make_user, org_id, "catlogistics@example.test", "logistics_officer"
    )
    assert api_client.get("/api/v1/catalogue/commodities").status_code == 403

    # Authenticated user with no organisation membership at all -> denied.
    outsider = make_user(email="catloner@example.test", verified=True)
    api_client.force_authenticate(user=outsider)
    assert api_client.get("/api/v1/catalogue/commodities").status_code == 403


def test_catalogue_access_follows_active_organisation_not_any_membership(
    api_client, make_user
):
    _, org_a = _owner(api_client, make_user, "ownera@example.test", "Dual Org A")
    # Same individual: finance officer (no catalogue.view) in A,
    # general member (catalogue.view) in B.
    shared = _invite_and_accept(
        api_client, make_user, org_a, "shared@example.test", "finance_officer"
    )
    owner_b = make_user(email="ownerb@example.test", verified=True)
    api_client.force_authenticate(user=owner_b)
    org_b = api_client.post("/api/v1/organisations", {"name": "Dual Org B"}, format="json").json()[
        "id"
    ]
    # Invite the existing shared user into B and accept as that user.
    api_client.force_authenticate(user=owner_b)
    _switch(api_client, org_b)
    index = len(mail.outbox)
    roles = api_client.get(f"/api/v1/organisations/{org_b}/roles").json()
    general_id = next(r for r in roles if r["system_key"] == "general_member")["id"]
    invited = api_client.post(
        f"/api/v1/organisations/{org_b}/invitations",
        {"email": "shared@example.test", "role_id": general_id},
        format="json",
    )
    assert invited.status_code == 201, invited.content
    token = extract_token_from_outbox(index)
    api_client.force_authenticate(user=shared)
    accepted = api_client.post("/api/v1/invitations/accept", {"token": token}, format="json")
    assert accepted.status_code == 201, accepted.content

    # Active organisation is A (finance officer, no catalogue.view) -> denied,
    # even though the user holds catalogue.view through organisation B.
    _switch(api_client, org_a)
    assert api_client.get("/api/v1/catalogue/commodities").status_code == 403

    # Switching the active organisation to B -> allowed.
    _switch(api_client, org_b)
    assert api_client.get("/api/v1/catalogue/commodities").status_code == 200
