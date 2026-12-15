from django.urls import path

from suppliers import views

urlpatterns = [
    path(
        "organisations/<uuid:organisation_id>/producers",
        views.producer_list_create,
        name="producer-list-create",
    ),
    path(
        "organisations/<uuid:organisation_id>/producers/<uuid:producer_id>",
        views.producer_detail,
        name="producer-detail",
    ),
    path(
        "organisations/<uuid:organisation_id>/producers/<uuid:producer_id>/commodities",
        views.producer_commodity_create,
        name="producer-commodity-create",
    ),
    path(
        "organisations/<uuid:organisation_id>/producers/<uuid:producer_id>/commodities/<uuid:link_id>",
        views.producer_commodity_delete,
        name="producer-commodity-delete",
    ),
    path(
        "organisations/<uuid:organisation_id>/producers/<uuid:producer_id>/locations",
        views.location_list_create,
        name="location-list-create",
    ),
    path(
        "organisations/<uuid:organisation_id>/producers/<uuid:producer_id>/locations/<uuid:location_id>",
        views.location_detail,
        name="location-detail",
    ),
    path(
        "organisations/<uuid:organisation_id>/production-records",
        views.production_record_list_create,
        name="production-record-list-create",
    ),
    path(
        "organisations/<uuid:organisation_id>/production-records/<uuid:record_id>",
        views.production_record_detail,
        name="production-record-detail",
    ),
]
