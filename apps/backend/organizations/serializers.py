import uuid

from rest_framework import serializers

from identity.serializers import EmailField
from organizations.permissions import PERMISSIONS


class OrganisationCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    organisation_type = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )


class OrganisationUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, required=False)
    organisation_type = serializers.CharField(max_length=100, required=False, allow_blank=True)


class SwitchOrganisationSerializer(serializers.Serializer):
    organisation_id = serializers.UUIDField()


class InvitationCreateSerializer(serializers.Serializer):
    email = EmailField()
    role_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class InvitationAcceptSerializer(serializers.Serializer):
    token = serializers.CharField(write_only=True)


class RoleSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100, required=False)
    permissions = serializers.ListField(child=serializers.CharField(max_length=100), required=False)

    def validate_permissions(self, value):
        unknown = [p for p in value if p not in PERMISSIONS]
        if unknown:
            raise serializers.ValidationError(f"Unknown permission(s): {', '.join(unknown)}")
        return value


class AssignRoleSerializer(serializers.Serializer):
    role_id = serializers.UUIDField()


def parse_uuid(value, field="id"):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        raise serializers.ValidationError({field: ["Invalid identifier."]}) from None


class InvitationInspectSerializer(serializers.Serializer):
    email = EmailField()
    token = serializers.CharField(write_only=True)


class EmailDomainSerializer(serializers.Serializer):
    domain = serializers.CharField(max_length=253)
