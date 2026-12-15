"""Phase 3: procurement requirements, sourcing, aggregation, deliveries."""

import uuid
from decimal import Decimal

import pytest
from django.core import mail

from tests.conftest import extract_token_from_outbox

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _locmem_email(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    mail.outbox = []


def _switch(api_client, organisation_id):
    switched = api_client.post(
        "/api/v1/me/switch-organisation",
        {"organisation_id": organisation_id},
        format="json",
    )
    assert switched.status_code == 200, switched.content


def _owner(api_client, make_user, email="owner3@example.test", org_name="Trader Org"):
    user = make_user(email=email, verified=True)
    api_client.force_authenticate(user=user)
    org_id = api_client.post("/api/v1/organisations", {"name": org_name}, format="json").json()[
        "id"
    ]
    _switch(api_client, org_id)
    return user, org_id


def _catalogue_id(api_client, path, code):
    items = api_client.get(path).json()
    return next(i for i in items if i["code"] == code)["id"]


def _maize(api_client):
    return _catalogue_id(api_client, "/api/v1/catalogue/commodities", "MAIZE")


def _soy(api_client):
    return _catalogue_id(api_client, "/api/v1/catalogue/commodities", "SOYBEANS")


def _kg(api_client):
    return _catalogue_id(api_client, "/api/v1/catalogue/units", "kg")


def _other_unit(api_client):
    items = api_client.get("/api/v1/catalogue/units").json()
    return next(i for i in items if i["code"] != "kg")["id"]


def _producer(api_client, org_id, name, commodity_id=None, with_location=False):
    pid = api_client.post(
        f"/api/v1/organisations/{org_id}/producers",
        {"display_name": name},
        format="json",
    ).json()["id"]
    location_id = None
    if with_location:
        location_id = api_client.post(
            f"/api/v1/organisations/{org_id}/producers/{pid}/locations",
            {"name": f"{name} Field"},
            format="json",
        ).json()["id"]
    if commodity_id:
        linked = api_client.post(
            f"/api/v1/organisations/{org_id}/producers/{pid}/commodities",
            {"commodity_id": commodity_id},
            format="json",
        )
        assert linked.status_code == 201, linked.content
    return pid, location_id


def _requirement(api_client, org_id, lines):
    created = api_client.post(
        f"/api/v1/organisations/{org_id}/procurement-requirements",
        {"title": "Maize purchase Q1", "lines": lines},
        format="json",
    )
    assert created.status_code == 201, created.content
    return created.json()


def _open(api_client, org_id, requirement_id):
    opened = api_client.post(
        f"/api/v1/organisations/{org_id}/procurement-requirements/{requirement_id}/transitions",
        {"status": "open"},
        format="json",
    )
    assert opened.status_code == 200, opened.content
    return opened.json()


def _deliver(api_client, org_id, requirement_id, line_id, quantity, kg_id, **extra):
    payload = {
        "requirement_line_id": line_id,
        "quantity": str(quantity),
        "unit_id": kg_id,
        "delivery_date": "2026-12-20",
    }
    payload.update(extra)
    return api_client.post(
        f"/api/v1/organisations/{org_id}/procurement-requirements/{requirement_id}/deliveries",
        payload,
        format="json",
    )


def _invite_and_accept(api_client, make_user, organisation_id, email, system_key):
    roles = api_client.get(f"/api/v1/organisations/{organisation_id}/roles").json()
    role_id = next(r for r in roles if r["system_key"] == system_key)["id"]
    index = len(mail.outbox)
    invited = api_client.post(
        f"/api/v1/organisations/{organisation_id}/invitations",
        {"email": email, "role_id": role_id},
        format="json",
    )
    assert invited.status_code == 201, invited.content
    token = extract_token_from_outbox(index)
    user = make_user(email=email, verified=True)
    api_client.force_authenticate(user=user)
    accepted = api_client.post("/api/v1/invitations/accept", {"token": token}, format="json")
    assert accepted.status_code == 201, accepted.content
    _switch(api_client, organisation_id)
    return user


def test_requirement_sourcing_delivery_fulfilment_flow(api_client, make_user):
    _, org_id = _owner(api_client, make_user)
    maize_id, kg_id, other_unit = _maize(api_client), _kg(api_client), _other_unit(api_client)
    producer_id, location_id = _producer(
        api_client, org_id, "Linked Farmer", maize_id, with_location=True
    )
    unlinked_id, _ = _producer(api_client, org_id, "Unlinked Farmer")
    other_producer_id, other_location_id = _producer(
        api_client, org_id, "Other Farmer", maize_id, with_location=True
    )

    req = _requirement(
        api_client,
        org_id,
        [{"commodity_id": maize_id, "quantity_required": "1000", "unit_id": kg_id}],
    )
    rid = req["id"]
    line_id = req["lines"][0]["id"]
    assert req["status"] == "draft"
    assert req["reference"].startswith("REQ-")

    # Derived states cannot be set manually; sourcing needs an open requirement.
    bad_transition = api_client.post(
        f"/api/v1/organisations/{org_id}/procurement-requirements/{rid}/transitions",
        {"status": "fulfilled"},
        format="json",
    )
    assert bad_transition.status_code == 400
    draft_sourcing = api_client.post(
        f"/api/v1/organisations/{org_id}/procurement-requirements/{rid}/sourcing-records",
        {
            "requirement_line_id": line_id,
            "producer_id": producer_id,
            "quantity": "10",
            "unit_id": kg_id,
            "sourced_date": "2026-12-18",
        },
        format="json",
    )
    assert draft_sourcing.status_code == 400

    _open(api_client, org_id, rid)

    def sourcing(**overrides):
        payload = {
            "requirement_line_id": line_id,
            "producer_id": producer_id,
            "production_location_id": location_id,
            "quantity": "500",
            "unit_id": kg_id,
            "sourced_date": "2026-12-18",
        }
        payload.update(overrides)
        return api_client.post(
            f"/api/v1/organisations/{org_id}/procurement-requirements/{rid}/sourcing-records",
            payload,
            format="json",
        )

    assert sourcing(unit_id=other_unit).status_code == 400
    assert sourcing(producer_id=unlinked_id, production_location_id=None).status_code == 400
    assert sourcing(production_location_id=other_location_id).status_code == 400
    created = sourcing()
    assert created.status_code == 201, created.content
    sourcing_id = created.json()["id"]
    assert created.json()["producer_name"] == "Linked Farmer"

    committed = api_client.patch(
        f"/api/v1/organisations/{org_id}/sourcing-records/{sourcing_id}",
        {"status": "committed"},
        format="json",
    )
    assert committed.status_code == 200
    backwards = api_client.patch(
        f"/api/v1/organisations/{org_id}/sourcing-records/{sourcing_id}",
        {"status": "planned"},
        format="json",
    )
    assert backwards.status_code == 400

    # Over-fulfilment is rejected; rejected deliveries never count.
    assert _deliver(api_client, org_id, rid, line_id, 1001, kg_id).status_code == 400
    first = _deliver(api_client, org_id, rid, line_id, 400, kg_id)
    assert first.status_code == 201, first.content
    rejected = _deliver(api_client, org_id, rid, line_id, 100, kg_id, outcome="rejected")
    assert rejected.status_code == 201

    current = api_client.get(
        f"/api/v1/organisations/{org_id}/procurement-requirements/{rid}"
    ).json()
    assert current["status"] == "partially_fulfilled"
    assert Decimal(current["lines"][0]["quantity_delivered"]) == Decimal("400")
    assert Decimal(current["lines"][0]["quantity_remaining"]) == Decimal("600")

    final = _deliver(api_client, org_id, rid, line_id, 600, kg_id)
    assert final.status_code == 201
    done = api_client.get(f"/api/v1/organisations/{org_id}/procurement-requirements/{rid}").json()
    assert done["status"] == "fulfilled"
    assert _deliver(api_client, org_id, rid, line_id, 1, kg_id).status_code == 400

    audit = api_client.get(f"/api/v1/organisations/{org_id}/audit").json()
    actions = {e["action"] for e in audit}
    assert {
        "procurement.requirement_created",
        "procurement.requirement_transitioned",
        "procurement.sourcing_created",
        "procurement.delivery_created",
    } <= actions


def test_multi_line_requirement_fulfilled_only_when_all_lines_complete(api_client, make_user):
    _, org_id = _owner(api_client, make_user, "multi3@example.test", "Multi Org")
    kg_id = _kg(api_client)
    req = _requirement(
        api_client,
        org_id,
        [
            {"commodity_id": _maize(api_client), "quantity_required": "10", "unit_id": kg_id},
            {"commodity_id": _soy(api_client), "quantity_required": "20", "unit_id": kg_id},
        ],
    )
    rid = req["id"]
    _open(api_client, org_id, rid)
    maize_line, soy_line = req["lines"][0]["id"], req["lines"][1]["id"]

    assert _deliver(api_client, org_id, rid, maize_line, 10, kg_id).status_code == 201
    mid = api_client.get(f"/api/v1/organisations/{org_id}/procurement-requirements/{rid}").json()
    assert mid["status"] == "partially_fulfilled"

    assert _deliver(api_client, org_id, rid, soy_line, 20, kg_id).status_code == 201
    done = api_client.get(f"/api/v1/organisations/{org_id}/procurement-requirements/{rid}").json()
    assert done["status"] == "fulfilled"


def test_aggregation_batch_collection_flow_and_validation(api_client, make_user):
    _, org_id = _owner(api_client, make_user, "agg3@example.test", "Agg Org")
    maize_id, kg_id, other_unit = _maize(api_client), _kg(api_client), _other_unit(api_client)
    producer_id, location_id = _producer(
        api_client, org_id, "Agg Farmer", maize_id, with_location=True
    )
    unlinked_id, _ = _producer(api_client, org_id, "Agg Unlinked")

    batch = api_client.post(
        f"/api/v1/organisations/{org_id}/aggregation-batches",
        {
            "title": "December maize aggregation",
            "commodity_id": maize_id,
            "unit_id": kg_id,
            "target_quantity": "500",
        },
        format="json",
    )
    assert batch.status_code == 201, batch.content
    batch = batch.json()
    bid = batch["id"]
    assert batch["status"] == "planned"
    assert batch["reference"].startswith("AGG-")

    def collect(**overrides):
        payload = {
            "producer_id": producer_id,
            "production_location_id": location_id,
            "quantity": "120",
            "unit_id": kg_id,
            "collection_date": "2026-12-20",
        }
        payload.update(overrides)
        return api_client.post(
            f"/api/v1/organisations/{org_id}/aggregation-batches/{bid}/collections",
            payload,
            format="json",
        )

    assert collect().status_code == 400  # batch not open yet

    bad_transition = api_client.post(
        f"/api/v1/organisations/{org_id}/aggregation-batches/{bid}/transitions",
        {"status": "closed"},
        format="json",
    )
    assert bad_transition.status_code == 400
    opened = api_client.post(
        f"/api/v1/organisations/{org_id}/aggregation-batches/{bid}/transitions",
        {"status": "open"},
        format="json",
    )
    assert opened.status_code == 200

    assert collect(unit_id=other_unit).status_code == 400
    assert collect(producer_id=unlinked_id, production_location_id=None).status_code == 400
    assert collect(commodity_id=_soy(api_client)).status_code == 400

    accepted = collect()
    assert accepted.status_code == 201, accepted.content
    assert accepted.json()["outcome"] == "accepted"
    rejected = collect(quantity="30", outcome="rejected")
    assert rejected.status_code == 201

    current = api_client.get(f"/api/v1/organisations/{org_id}/aggregation-batches/{bid}").json()
    assert Decimal(current["quantity_collected"]) == Decimal("120")
    collections = api_client.get(
        f"/api/v1/organisations/{org_id}/aggregation-batches/{bid}/collections"
    ).json()
    assert len(collections) == 2

    closed = api_client.post(
        f"/api/v1/organisations/{org_id}/aggregation-batches/{bid}/transitions",
        {"status": "closed"},
        format="json",
    )
    assert closed.status_code == 200
    assert collect().status_code == 400

    audit = api_client.get(f"/api/v1/organisations/{org_id}/audit").json()
    actions = {e["action"] for e in audit}
    assert {
        "aggregation.batch_created",
        "aggregation.batch_transitioned",
        "aggregation.collection_recorded",
    } <= actions


def test_delivery_can_reference_matching_batch_only(api_client, make_user):
    _, org_id = _owner(api_client, make_user, "batchlink3@example.test", "Batch Link Org")
    kg_id = _kg(api_client)
    maize_id, soy_id = _maize(api_client), _soy(api_client)

    def make_batch(commodity_id, title):
        batch = api_client.post(
            f"/api/v1/organisations/{org_id}/aggregation-batches",
            {"title": title, "commodity_id": commodity_id, "unit_id": kg_id},
            format="json",
        ).json()
        api_client.post(
            f"/api/v1/organisations/{org_id}/aggregation-batches/{batch['id']}/transitions",
            {"status": "open"},
            format="json",
        )
        return batch

    maize_batch = make_batch(maize_id, "Maize batch")
    soy_batch = make_batch(soy_id, "Soy batch")

    req = _requirement(
        api_client,
        org_id,
        [{"commodity_id": maize_id, "quantity_required": "100", "unit_id": kg_id}],
    )
    rid, line_id = req["id"], req["lines"][0]["id"]
    _open(api_client, org_id, rid)

    linked = _deliver(
        api_client, org_id, rid, line_id, 40, kg_id, aggregation_batch_id=maize_batch["id"]
    )
    assert linked.status_code == 201, linked.content
    assert linked.json()["aggregation_batch_reference"] == maize_batch["reference"]

    mismatched = _deliver(
        api_client, org_id, rid, line_id, 10, kg_id, aggregation_batch_id=soy_batch["id"]
    )
    assert mismatched.status_code == 400
    unknown = _deliver(
        api_client, org_id, rid, line_id, 10, kg_id, aggregation_batch_id=str(uuid.uuid4())
    )
    assert unknown.status_code == 400


def test_phase3_rbac_and_cross_tenant(api_client, make_user):
    owner, org_id = _owner(api_client, make_user, "rbac3@example.test", "RBAC3 Org")
    maize_id, kg_id = _maize(api_client), _kg(api_client)
    req = _requirement(
        api_client,
        org_id,
        [
            {
                "commodity_id": maize_id,
                "quantity_required": "5",
                "unit_id": kg_id,
            }
        ],
    )

    # Finance officer: no procurement or aggregation permissions.
    _invite_and_accept(api_client, make_user, org_id, "fin3@example.test", "finance_officer")
    assert (
        api_client.get(f"/api/v1/organisations/{org_id}/procurement-requirements").status_code
        == 403
    )
    assert api_client.get(f"/api/v1/organisations/{org_id}/aggregation-batches").status_code == 403

    # General member: read-only for both domains.
    api_client.force_authenticate(user=owner)
    _switch(api_client, org_id)
    _invite_and_accept(api_client, make_user, org_id, "gen3@example.test", "general_member")
    assert (
        api_client.get(f"/api/v1/organisations/{org_id}/procurement-requirements").status_code
        == 200
    )
    assert api_client.get(f"/api/v1/organisations/{org_id}/aggregation-batches").status_code == 200
    denied_create = api_client.post(
        f"/api/v1/organisations/{org_id}/procurement-requirements",
        {
            "title": "Nope",
            "lines": [
                {
                    "commodity_id": maize_id,
                    "quantity_required": "1",
                    "unit_id": kg_id,
                }
            ],
        },
        format="json",
    )
    assert denied_create.status_code == 403

    # Logistics officer: aggregation read-only, no procurement access.
    api_client.force_authenticate(user=owner)
    _switch(api_client, org_id)
    _invite_and_accept(api_client, make_user, org_id, "log3@example.test", "logistics_officer")
    assert api_client.get(f"/api/v1/organisations/{org_id}/aggregation-batches").status_code == 200
    assert (
        api_client.get(f"/api/v1/organisations/{org_id}/procurement-requirements").status_code
        == 403
    )
    assert (
        api_client.post(
            f"/api/v1/organisations/{org_id}/aggregation-batches",
            {"title": "Nope", "commodity_id": maize_id, "unit_id": kg_id},
            format="json",
        ).status_code
        == 403
    )

    # Cross-tenant: another organisation's owner cannot read or guess ids.
    other, org_b = _owner(api_client, make_user, "other3@example.test", "Other3 Org")
    assert (
        api_client.get(f"/api/v1/organisations/{org_id}/procurement-requirements").status_code
        == 403
    )
    assert (
        api_client.get(
            f"/api/v1/organisations/{org_id}/procurement-requirements/{req['id']}"
        ).status_code
        == 403
    )
    assert (
        api_client.get(
            f"/api/v1/organisations/{org_b}/procurement-requirements/{req['id']}"
        ).status_code
        == 404
    )

    # Organisation-less user denied.
    loner = make_user(email="loner3@example.test", verified=True)
    api_client.force_authenticate(user=loner)
    assert api_client.get(f"/api/v1/organisations/{org_b}/aggregation-batches").status_code == 403
