from django.urls import path

from organizations import views

urlpatterns = [
    path("permissions", views.permission_catalogue, name="permission-catalogue"),
    path("organisations", views.create_organisation, name="organisation-create"),
    path(
        "organisations/<uuid:organisation_id>",
        views.organisation_detail,
        name="organisation-detail",
    ),
    path(
        "organisations/<uuid:organisation_id>/suspend",
        views.suspend_organisation,
        name="organisation-suspend",
    ),
    path(
        "organisations/<uuid:organisation_id>/reactivate",
        views.reactivate_organisation,
        name="organisation-reactivate",
    ),
    path(
        "organisations/<uuid:organisation_id>/close",
        views.close_organisation,
        name="organisation-close",
    ),
    path("organisations/<uuid:organisation_id>/members", views.member_list, name="member-list"),
    path(
        "organisations/<uuid:organisation_id>/members/<uuid:membership_id>/revoke",
        views.revoke_member,
        name="member-revoke",
    ),
    path(
        "organisations/<uuid:organisation_id>/members/<uuid:membership_id>/suspend",
        views.suspend_member,
        name="member-suspend",
    ),
    path(
        "organisations/<uuid:organisation_id>/members/<uuid:membership_id>/reactivate",
        views.reactivate_member,
        name="member-reactivate",
    ),
    path(
        "organisations/<uuid:organisation_id>/members/<uuid:membership_id>/roles",
        views.assign_role,
        name="member-assign-role",
    ),
    path(
        "organisations/<uuid:organisation_id>/members/<uuid:membership_id>/roles/<uuid:role_id>",
        views.remove_role,
        name="member-remove-role",
    ),
    path(
        "organisations/<uuid:organisation_id>/invitations",
        views.create_invitation,
        name="invitation-create",
    ),
    path("invitations/accept", views.accept_invitation, name="invitation-accept"),
    path("invitations/inspect", views.inspect_invitation, name="invitation-inspect"),
    path(
        "organisations/<uuid:organisation_id>/invitations/list",
        views.invitation_list,
        name="invitation-list",
    ),
    path(
        "organisations/<uuid:organisation_id>/invitations/<uuid:invitation_id>/revoke",
        views.invitation_revoke,
        name="invitation-revoke",
    ),
    path(
        "organisations/<uuid:organisation_id>/email-domains",
        views.email_domain_list_create,
        name="email-domain-list-create",
    ),
    path(
        "organisations/<uuid:organisation_id>/email-domains/<uuid:domain_id>/verify",
        views.email_domain_complete_verification,
        name="email-domain-verify",
    ),
    path(
        "organisations/<uuid:organisation_id>/roles",
        views.role_list_create,
        name="role-list-create",
    ),
    path(
        "organisations/<uuid:organisation_id>/roles/<uuid:role_id>",
        views.role_detail,
        name="role-detail",
    ),
    path("organisations/<uuid:organisation_id>/audit", views.audit_list, name="organisation-audit"),
    path("me/organisations", views.my_organisations, name="my-organisations"),
    path("me/switch-organisation", views.switch_organisation, name="switch-organisation"),
]
