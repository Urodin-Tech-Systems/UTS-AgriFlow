from django.urls import path

from procurement import views

urlpatterns = [
    path(
        "organisations/<uuid:organisation_id>/procurement-requirements",
        views.requirement_list_create,
        name="procurement-requirement-list-create",
    ),
    path(
        "organisations/<uuid:organisation_id>/procurement-requirements/<uuid:requirement_id>",
        views.requirement_detail,
        name="procurement-requirement-detail",
    ),
    path(
        "organisations/<uuid:organisation_id>/procurement-requirements/<uuid:requirement_id>/transitions",
        views.requirement_transition,
        name="procurement-requirement-transition",
    ),
    path(
        "organisations/<uuid:organisation_id>/procurement-requirements/<uuid:requirement_id>/lines",
        views.requirement_line_create,
        name="procurement-requirement-line-create",
    ),
    path(
        "organisations/<uuid:organisation_id>/procurement-requirements/<uuid:requirement_id>/sourcing-records",
        views.sourcing_list_create,
        name="procurement-sourcing-list-create",
    ),
    path(
        "organisations/<uuid:organisation_id>/sourcing-records/<uuid:record_id>",
        views.sourcing_update,
        name="procurement-sourcing-update",
    ),
    path(
        "organisations/<uuid:organisation_id>/procurement-requirements/<uuid:requirement_id>/deliveries",
        views.delivery_list_create,
        name="procurement-delivery-list-create",
    ),
    path(
        "organisations/<uuid:organisation_id>/delivery-records/<uuid:delivery_id>",
        views.delivery_update,
        name="procurement-delivery-update",
    ),
]
