"""Phase 3 review remediation: status recomputation, over-fulfilment, batch integrity."""

from decimal import Decimal

import pytest

from tests.integration.test_phase3_procurement_aggregation import (
    _deliver,
    _kg,
    _maize,
    _open,
    _other_unit,
    _owner,
    _producer,
    _requirement,
    _soy,
)

pytestmark = pytest.mark.django_db


def _get_req(api_client, org_id, rid):
    return api_client.get(f"/api/v1/organisations/{org_id}/procurement-requirements/{rid}").json()


def _patched_delivery(api_client, org_id, did, payload):
    return api_client.patch(
        f"/api/v1/organisations/{org_id}/delivery-records/{did}", payload, format="json"
    )


def _open_requirement(api_client, org_id, maize_id, kg_id, qty="100"):
    req = _requirement(
        api_client,
        org_id,
        [{"commodity_id": maize_id, "quantity_required": qty, "unit_id": kg_id}],
    )
    _open(api_client, org_id, req["id"])
    return req["id"], req["lines"][0]["id"]


def test_delivery_corrections_recompute_requirement_status(api_client, make_user):
    _, org_id = _owner(
        api_client, make_user, "remed1@example.test", "Remediation One"
    )
    maize_id, kg_id = _maize(api_client), _kg(api_client)
    rid, line_id = _open_requirement(api_client, org_id, maize_id, kg_id)

    delivery = _deliver(api_client, org_id, rid, line_id, 100, kg_id)
    assert delivery.status_code == 201, delivery.content
    did = delivery.json()["id"]
    assert _get_req(api_client, org_id, rid)["status"] == "fulfilled"

    # Finding 1: rejecting the final received delivery reopens the requirement.
    rejected = _patched_delivery(api_client, org_id, did, {"outcome": "rejected"})
    assert rejected.status_code == 200, rejected.content
    current = _get_req(api_client, org_id, rid)
    assert current["status"] == "open"
    assert Decimal(current["lines"][0]["quantity_delivered"]) == Decimal("0")

    # Receiving it again at a smaller quantity becomes partially fulfilled.
    received = _patched_delivery(
        api_client, org_id, did, {"outcome": "received", "quantity": "40"}
    )
    assert received.status_code == 200, received.content
    assert _get_req(api_client, org_id, rid)["status"] == "partially_fulfilled"

    # Quantity correction back to the full amount restores fulfilled,
    # and reducing it again moves back to partially fulfilled.
    full = _patched_delivery(api_client, org_id, did, {"quantity": "100"})
    assert full.status_code == 200, full.content
    assert _get_req(api_client, org_id, rid)["status"] == "fulfilled"

    reduced = _patched_delivery(api_client, org_id, did, {"quantity": "60"})
    assert reduced.status_code == 200, reduced.content
    assert _get_req(api_client, org_id, rid)["status"] == "partially_fulfilled"


def test_closed_requirements_are_not_reopened_by_delivery_corrections(api_client, make_user):
    _, org_id = _owner(api_client, make_user, "remed2@example.test", "Remediation Two")
    maize_id, kg_id = _maize(api_client), _kg(api_client)

    # Cancelled: a partially fulfilled requirement is cancelled, then a
    # delivery correction attempt must be rejected and status preserved.
    rid, line_id = _open_requirement(api_client, org_id, maize_id, kg_id)
    delivery = _deliver(api_client, org_id, rid, line_id, 10, kg_id)
    assert delivery.status_code == 201, delivery.content
    cancelled = api_client.post(
        f"/api/v1/organisations/{org_id}/procurement-requirements/{rid}/transitions",
        {"status": "cancelled"},
        format="json",
    )
    assert cancelled.status_code == 200, cancelled.content
    attempt = _patched_delivery(
        api_client, org_id, delivery.json()["id"], {"outcome": "rejected"}
    )
    assert attempt.status_code == 400
    assert _get_req(api_client, org_id, rid)["status"] == "cancelled"

    # Expired: same preservation through the expired path.
    rid2, line2 = _open_requirement(api_client, org_id, maize_id, kg_id)
    delivery2 = _deliver(api_client, org_id, rid2, line2, 10, kg_id)
    assert delivery2.status_code == 201, delivery2.content
    expired = api_client.post(
        f"/api/v1/organisations/{org_id}/procurement-requirements/{rid2}/transitions",
        {"status": "expired"},
        format="json",
    )
    assert expired.status_code == 200, expired.content
    attempt2 = _patched_delivery(
        api_client, org_id, delivery2.json()["id"], {"quantity": "5"}
    )
    assert attempt2.status_code == 400
    assert _get_req(api_client, org_id, rid2)["status"] == "expired"


def test_sequential_overfulfilment_and_rejected_capacity(api_client, make_user):
    _, org_id = _owner(api_client, make_user, "remed3@example.test", "Remediation Three")
    maize_id, kg_id = _maize(api_client), _kg(api_client)
    rid, line_id = _open_requirement(api_client, org_id, maize_id, kg_id)

    first = _deliver(api_client, org_id, rid, line_id, 80, kg_id)
    assert first.status_code == 201, first.content
    first_id = first.json()["id"]

    # Sequential creation may not exceed the required quantity.
    assert _deliver(api_client, org_id, rid, line_id, 30, kg_id).status_code == 400

    # Rejected deliveries do not consume fulfilment capacity.
    rejected = _deliver(api_client, org_id, rid, line_id, 100, kg_id, outcome="rejected")
    assert rejected.status_code == 201, rejected.content
    rejected_id = rejected.json()["id"]
    assert _get_req(api_client, org_id, rid)["status"] == "partially_fulfilled"

    # Updates may not introduce over-fulfilment either.
    assert _patched_delivery(api_client, org_id, first_id, {"quantity": "101"}).status_code == 400
    assert (
        _patched_delivery(
            api_client, org_id, rejected_id, {"outcome": "received", "quantity": "30"}
        ).status_code
        == 400
    )

    # Rejecting the first delivery releases capacity; the previously
    # rejected record can then be received within the limit.
    released = _patched_delivery(api_client, org_id, first_id, {"outcome": "rejected"})
    assert released.status_code == 200, released.content
    assert _get_req(api_client, org_id, rid)["status"] == "open"

    received = _patched_delivery(
        api_client, org_id, rejected_id, {"outcome": "received", "quantity": "100"}
    )
    assert received.status_code == 200, received.content
    assert _get_req(api_client, org_id, rid)["status"] == "fulfilled"


def _make_batch(api_client, org_id, maize_id, kg_id, title="Editable batch"):
    created = api_client.post(
        f"/api/v1/organisations/{org_id}/aggregation-batches",
        {"title": title, "commodity_id": maize_id, "unit_id": kg_id},
        format="json",
    )
    assert created.status_code == 201, created.content
    return created.json()


def _patch_batch(api_client, org_id, bid, payload):
    return api_client.patch(
        f"/api/v1/organisations/{org_id}/aggregation-batches/{bid}", payload, format="json"
    )


def _get_batch(api_client, org_id, bid):
    return api_client.get(f"/api/v1/organisations/{org_id}/aggregation-batches/{bid}").json()


def test_batch_commodity_and_unit_changeable_before_references(api_client, make_user):
    _, org_id = _owner(api_client, make_user, "remed4@example.test", "Remediation Four")
    maize_id, soy_id, kg_id, other_id = (
        _maize(api_client),
        _soy(api_client),
        _kg(api_client),
        _other_unit(api_client),
    )
    batch = _make_batch(api_client, org_id, maize_id, kg_id)
    bid = batch["id"]

    changed = _patch_batch(api_client, org_id, bid, {"commodity_id": soy_id, "unit_id": other_id})
    assert changed.status_code == 200, changed.content
    current = _get_batch(api_client, org_id, bid)
    assert current["commodity_id"] == soy_id
    assert current["unit_id"] == other_id


def test_batch_commodity_and_unit_locked_after_references(api_client, make_user):
    _, org_id = _owner(api_client, make_user, "remed5@example.test", "Remediation Five")
    maize_id, soy_id, kg_id, other_id = (
        _maize(api_client),
        _soy(api_client),
        _kg(api_client),
        _other_unit(api_client),
    )
    producer_id, location_id = _producer(api_client, org_id, "Lock Farmer", maize_id, True)

    # (a) Locked by collection records.
    batch = _make_batch(api_client, org_id, maize_id, kg_id, "Collection batch")
    bid = batch["id"]
    opened = api_client.post(
        f"/api/v1/organisations/{org_id}/aggregation-batches/{bid}/transitions",
        {"status": "open"},
        format="json",
    )
    assert opened.status_code == 200, opened.content
    collected = api_client.post(
        f"/api/v1/organisations/{org_id}/aggregation-batches/{bid}/collections",
        {
            "producer_id": producer_id,
            "production_location_id": location_id,
            "quantity": "10",
            "unit_id": kg_id,
            "collection_date": "2026-12-20",
        },
        format="json",
    )
    assert collected.status_code == 201, collected.content

    assert _patch_batch(api_client, org_id, bid, {"commodity_id": soy_id}).status_code == 400
    assert _patch_batch(api_client, org_id, bid, {"unit_id": other_id}).status_code == 400
    # Safe metadata updates continue to work; values are unchanged.
    titled = _patch_batch(api_client, org_id, bid, {"title": "Renamed batch"})
    assert titled.status_code == 200, titled.content
    current = _get_batch(api_client, org_id, bid)
    assert current["commodity_id"] == maize_id
    assert current["unit_id"] == kg_id
    assert current["title"] == "Renamed batch"

    # (b) Locked by a procurement delivery reference, with no collections.
    delivery_batch = _make_batch(api_client, org_id, maize_id, kg_id, "Delivery batch")
    dbid = delivery_batch["id"]
    rid, line_id = _open_requirement(api_client, org_id, maize_id, kg_id)
    delivery = _deliver(
        api_client, org_id, rid, line_id, 10, kg_id, aggregation_batch_id=dbid
    )
    assert delivery.status_code == 201, delivery.content
    collections = api_client.get(
        f"/api/v1/organisations/{org_id}/aggregation-batches/{dbid}/collections"
    ).json()
    assert collections == []

    assert _patch_batch(api_client, org_id, dbid, {"commodity_id": soy_id}).status_code == 400
    assert _patch_batch(api_client, org_id, dbid, {"unit_id": other_id}).status_code == 400
    current = _get_batch(api_client, org_id, dbid)
    assert current["commodity_id"] == maize_id
    assert current["unit_id"] == kg_id
