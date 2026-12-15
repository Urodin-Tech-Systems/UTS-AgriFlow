from django.urls import path

from commodities import views

urlpatterns = [
    path("catalogue/categories", views.category_list, name="catalogue-category-list"),
    path("catalogue/commodities", views.commodity_list, name="catalogue-commodity-list"),
    path(
        "catalogue/commodities/<uuid:commodity_id>",
        views.commodity_detail,
        name="catalogue-commodity-detail",
    ),
    path("catalogue/units", views.unit_list, name="catalogue-unit-list"),
    path("catalogue/grades", views.grade_list, name="catalogue-grade-list"),
    path(
        "catalogue/quality-attributes",
        views.quality_attribute_list,
        name="catalogue-quality-attribute-list",
    ),
]
