from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from identity.throttling import auth_attempt_allowed
from organizations import services
from organizations.models import MembershipStatus, OrganisationStatus
from organizations.permissions import PERMISSIONS
from organizations.serializers import (
    AssignRoleSerializer,
    EmailDomainSerializer,
    InvitationAcceptSerializer,
    InvitationCreateSerializer,
    InvitationInspectSerializer,
    OrganisationCreateSerializer,
    OrganisationUpdateSerializer,
    RoleSerializer,
    SwitchOrganisationSerializer,
)


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def permission_catalogue(request):
    return Response(PERMISSIONS)


@extend_schema(request=OrganisationCreateSerializer, responses={201: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_organisation(request):
    serializer = OrganisationCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = services.create_organisation(request.user, **serializer.validated_data)
    return Response(result, status=status.HTTP_201_CREATED)


@extend_schema(request=OrganisationUpdateSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def organisation_detail(request, organisation_id):
    if request.method == "PATCH":
        serializer = OrganisationUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            services.update_organisation(request.user, organisation_id, serializer.validated_data)
        )
    return Response(services.get_organisation(request.user, organisation_id))


@extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def suspend_organisation(request, organisation_id):
    return Response(
        services.set_organisation_status(
            request.user, organisation_id, OrganisationStatus.SUSPENDED
        )
    )


@extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def reactivate_organisation(request, organisation_id):
    return Response(
        services.set_organisation_status(request.user, organisation_id, OrganisationStatus.ACTIVE)
    )


@extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def close_organisation(request, organisation_id):
    return Response(
        services.set_organisation_status(request.user, organisation_id, OrganisationStatus.CLOSED)
    )


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def my_organisations(request):
    result = services.list_user_organisations(request.user)
    active_id = request.session.get("active_org_id")
    for entry in result:
        entry["is_active"] = active_id is not None and entry["id"] == active_id
    return Response(result)


@extend_schema(request=SwitchOrganisationSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def switch_organisation(request):
    serializer = SwitchOrganisationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = services.switch_organisation(
        request.user, serializer.validated_data["organisation_id"]
    )
    request.session["active_org_id"] = result["id"]
    return Response(result)


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def member_list(request, organisation_id):
    return Response(services.list_members(request.user, organisation_id))


@extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def revoke_member(request, organisation_id, membership_id):
    return Response(
        services.set_member_status(
            request.user, organisation_id, membership_id, MembershipStatus.REMOVED, "member.revoked"
        )
    )


@extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def suspend_member(request, organisation_id, membership_id):
    return Response(
        services.set_member_status(
            request.user,
            organisation_id,
            membership_id,
            MembershipStatus.SUSPENDED,
            "member.suspended",
        )
    )


@extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def reactivate_member(request, organisation_id, membership_id):
    return Response(
        services.set_member_status(
            request.user,
            organisation_id,
            membership_id,
            MembershipStatus.ACTIVE,
            "member.reactivated",
        )
    )


@extend_schema(request=AssignRoleSerializer, responses={204: None})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def assign_role(request, organisation_id, membership_id):
    serializer = AssignRoleSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    services.assign_role(
        request.user, organisation_id, membership_id, serializer.validated_data["role_id"]
    )
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(responses={204: None})
@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def remove_role(request, organisation_id, membership_id, role_id):
    services.remove_role_assignment(request.user, organisation_id, membership_id, role_id)
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(request=InvitationCreateSerializer, responses={201: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_invitation(request, organisation_id):
    serializer = InvitationCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = services.create_invitation(request.user, organisation_id, **serializer.validated_data)
    return Response(result, status=status.HTTP_201_CREATED)


@extend_schema(request=InvitationAcceptSerializer, responses={201: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def accept_invitation(request):
    serializer = InvitationAcceptSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = services.accept_invitation(request.user, serializer.validated_data["token"])
    return Response(result, status=status.HTTP_201_CREATED)


@extend_schema(
    request=RoleSerializer, responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT}
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def role_list_create(request, organisation_id):
    if request.method == "POST":
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = services.create_role(
            request.user,
            organisation_id,
            serializer.validated_data["name"],
            serializer.validated_data.get("permissions", []),
        )
        return Response(result, status=status.HTTP_201_CREATED)
    return Response(services.list_roles(request.user, organisation_id))


@extend_schema(request=RoleSerializer, responses={200: OpenApiTypes.OBJECT, 204: None})
@api_view(["PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def role_detail(request, organisation_id, role_id):
    if request.method == "DELETE":
        services.delete_role(request.user, organisation_id, role_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
    serializer = RoleSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = services.update_role(
        request.user,
        organisation_id,
        role_id,
        name=serializer.validated_data.get("name"),
        permissions=serializer.validated_data.get("permissions"),
    )
    return Response(result)


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def audit_list(request, organisation_id):
    return Response(services.list_audit_events(request.user, organisation_id))


@extend_schema(request=InvitationInspectSerializer, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([AllowAny])
def inspect_invitation(request):
    serializer = InvitationInspectSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    email = serializer.validated_data["email"]
    client_ip = request.META.get("REMOTE_ADDR", "unknown")
    if not auth_attempt_allowed("invitation-inspect", client_ip, email, 10):
        return Response({"detail": "Too many attempts."}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    result = services.inspect_invitation(email, serializer.validated_data["token"])
    return Response(result)


@extend_schema(responses={200: OpenApiTypes.OBJECT})
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def invitation_list(request, organisation_id):
    return Response(services.list_invitations(request.user, organisation_id))


@extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def invitation_revoke(request, organisation_id, invitation_id):
    return Response(services.revoke_invitation(request.user, organisation_id, invitation_id))


@extend_schema(
    request=EmailDomainSerializer, responses={200: OpenApiTypes.OBJECT, 201: OpenApiTypes.OBJECT}
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def email_domain_list_create(request, organisation_id):
    if request.method == "GET":
        return Response(services.list_email_domains(request.user, organisation_id))
    serializer = EmailDomainSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = services.verify_domain(
        request.user, organisation_id, serializer.validated_data["domain"]
    )
    return Response(result, status=status.HTTP_201_CREATED)


@extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def email_domain_complete_verification(request, organisation_id, domain_id):
    return Response(services.complete_domain_verification(request.user, organisation_id, domain_id))
