from django.urls import path

from aggregation import views

urlpatterns = [
    path(
        "organisations/<uuid:organisation_id>/aggregation-batches",
        views.batch_list_create,
        name="aggregation-batch-list-create",
    ),
    path(
        "organisations/<uuid:organisation_id>/aggregation-batches/<uuid:batch_id>",
        views.batch_detail,
        name="aggregation-batch-detail",
    ),
    path(
        "organisations/<uuid:organisation_id>/aggregation-batches/<uuid:batch_id>/transitions",
        views.batch_transition,
        name="aggregation-batch-transition",
    ),
    path(
        "organisations/<uuid:organisation_id>/aggregation-batches/<uuid:batch_id>/collections",
        views.collection_list_create,
        name="aggregation-collection-list-create",
    ),
]
