"""Organisation services: all business rules and tenant-context boundaries.

Views stay thin; every organisation-scoped operation verifies active
membership (and permission where required) here, then runs inside
``tenant_context`` so PostgreSQL RLS enforces the same boundary.
"""

import uuid

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from core.audit import record_audit
from core.tenancy import tenant_context, user_context
from core.tokens import hash_token
from identity.models import normalize_email_address
from organizations.models import (
    Invitation,
    InvitationStatus,
    Membership,
    MembershipRole,
    MembershipStatus,
    Organisation,
    OrganisationStatus,
    Role,
    RolePermission,
)
from organizations.permissions import PERMISSIONS, SYSTEM_ROLES


def _org_dict(org):
    return {
        "id": str(org.pk),
        "name": org.name,
        "organisation_type": org.organisation_type,
        "status": org.status,
        "created_at": org.created_at.isoformat() if org.created_at else None,
    }


def _role_dict(role, permissions=None):
    if permissions is None:
        permissions = sorted(role.permissions.values_list("permission", flat=True))
    return {
        "id": str(role.pk),
        "name": role.name,
        "system_key": role.system_key,
        "is_system": role.is_system,
        "permissions": list(permissions),
    }


def _membership_dict(membership, role_names=None):
    return {
        "id": str(membership.pk),
        "organisation_id": str(membership.organisation_id),
        "user_id": str(membership.user_id),
        "user_email": membership.user.email,
        "full_name": membership.user.full_name,
        "status": membership.status,
        "joined_at": membership.joined_at.isoformat() if membership.joined_at else None,
        "roles": role_names or [],
    }


def _permissions_for(membership):
    return set(
        RolePermission.objects.filter(role__membership_roles__membership=membership).values_list(
            "permission", flat=True
        )
    )


def get_active_membership(user, organisation_id):
    with user_context(user.pk, user.email):
        membership = (
            Membership.objects.select_related("organisation", "user")
            .filter(organisation_id=organisation_id, user=user)
            .first()
        )
    if membership is None:
        raise PermissionDenied("You are not a member of this organisation.")
    if membership.status != MembershipStatus.ACTIVE:
        raise PermissionDenied("Your membership is not active.")
    return membership


def require_permission(user, organisation_id, permission=None, allow_suspended_org=False):
    membership = get_active_membership(user, organisation_id)
    org = membership.organisation
    if org.status != OrganisationStatus.ACTIVE and not allow_suspended_org:
        raise PermissionDenied("This organisation is not active.")
    permissions = set()
    if permission is not None:
        with tenant_context(organisation_id, user.pk, user.email):
            permissions = _permissions_for(membership)
        if permission not in permissions:
            raise PermissionDenied("You do not have permission for this action.")
    return membership, permissions


def require_any_permission(user, organisation_id, keys):
    membership = get_active_membership(user, organisation_id)
    if membership.organisation.status != OrganisationStatus.ACTIVE:
        raise PermissionDenied("This organisation is not active.")
    with tenant_context(organisation_id, user.pk, user.email):
        permissions = _permissions_for(membership)
    if not (set(keys) & permissions):
        raise PermissionDenied("You do not have permission for this action.")
    return membership, permissions


def create_organisation(user, name, organisation_type=""):
    if not user.is_verified:
        raise PermissionDenied("Verify your email address before creating an organisation.")
    organisation_id = uuid.uuid4()
    with tenant_context(organisation_id, user.pk, user.email):
        org = Organisation.objects.create(
            id=organisation_id, name=name, organisation_type=organisation_type, created_by=user
        )
        owner_role = None
        for system_key, (display_name, perms) in SYSTEM_ROLES.items():
            role = Role.objects.create(
                organisation=org, name=display_name, system_key=system_key, is_system=True
            )
            RolePermission.objects.bulk_create(
                [RolePermission(organisation=org, role=role, permission=p) for p in perms]
            )
            if system_key == "owner":
                owner_role = role
        membership = Membership.objects.create(organisation=org, user=user)
        MembershipRole.objects.create(organisation=org, membership=membership, role=owner_role)
        record_audit(
            "organisation.created",
            actor=user,
            organisation=org,
            target_type="organisation",
            target_id=str(org.pk),
        )
    return _org_dict(org)


def _count_active_owners(organisation_id):
    return (
        MembershipRole.objects.filter(
            organisation_id=organisation_id,
            role__system_key="owner",
            membership__status=MembershipStatus.ACTIVE,
        )
        .values("membership")
        .distinct()
        .count()
    )


def _validate_permission_keys(permissions):
    unknown = [p for p in permissions if p not in PERMISSIONS]
    if unknown:
        raise ValidationError({"permissions": [f"Unknown permission(s): {', '.join(unknown)}"]})
    return sorted(set(permissions))


def list_roles(user, organisation_id):
    require_any_permission(user, organisation_id, ["role.manage", "member.assign_role"])
    with tenant_context(organisation_id, user.pk, user.email):
        roles = list(Role.objects.filter(organisation_id=organisation_id).order_by("name"))
        result = []
        for role in roles:
            perms = sorted(role.permissions.values_list("permission", flat=True))
            result.append(_role_dict(role, perms))
    return result


def create_role(user, organisation_id, name, permissions):
    require_permission(user, organisation_id, "role.manage")
    permissions = _validate_permission_keys(permissions)
    with tenant_context(organisation_id, user.pk, user.email):
        if Role.objects.filter(organisation_id=organisation_id, name=name).exists():
            raise ValidationError({"name": ["A role with this name already exists."]})
        org = Organisation.objects.get(pk=organisation_id)
        role = Role.objects.create(organisation=org, name=name)
        RolePermission.objects.bulk_create(
            [RolePermission(organisation=org, role=role, permission=p) for p in permissions]
        )
        record_audit(
            "role.created",
            actor=user,
            organisation=org,
            target_type="role",
            target_id=str(role.pk),
            metadata={"name": name},
        )
        result = _role_dict(role, permissions)
    return result


def _get_role_in_org(organisation_id, role_id):
    role = Role.objects.filter(organisation_id=organisation_id, pk=role_id).first()
    if role is None:
        raise ValidationError({"detail": "Role not found in this organisation."})
    return role


def update_role(user, organisation_id, role_id, name=None, permissions=None):
    require_permission(user, organisation_id, "role.manage")
    with tenant_context(organisation_id, user.pk, user.email):
        role = _get_role_in_org(organisation_id, role_id)
        if role.is_system:
            raise ValidationError({"detail": "System roles cannot be modified."})
        if name is not None:
            role.name = name
        role.save(update_fields=["name", "updated_at"])
        if permissions is not None:
            permissions = _validate_permission_keys(permissions)
            role.permissions.all().delete()
            RolePermission.objects.bulk_create(
                [
                    RolePermission(organisation_id=organisation_id, role=role, permission=p)
                    for p in permissions
                ]
            )
        record_audit(
            "role.updated",
            actor=user,
            organisation_id=organisation_id,
            target_type="role",
            target_id=str(role.pk),
        )
        result = _role_dict(role, sorted(role.permissions.values_list("permission", flat=True)))
    return result


def delete_role(user, organisation_id, role_id):
    require_permission(user, organisation_id, "role.manage")
    with tenant_context(organisation_id, user.pk, user.email):
        role = _get_role_in_org(organisation_id, role_id)
        if role.is_system:
            raise ValidationError({"detail": "System roles cannot be deleted."})
        role_id_str = str(role.pk)
        role.delete()
        record_audit(
            "role.deleted",
            actor=user,
            organisation_id=organisation_id,
            target_type="role",
            target_id=role_id_str,
        )


def list_members(user, organisation_id):
    require_permission(user, organisation_id, "member.list")
    with tenant_context(organisation_id, user.pk, user.email):
        memberships = (
            Membership.objects.filter(organisation_id=organisation_id)
            .select_related("user")
            .order_by("joined_at")
        )
        result = []
        for membership in memberships:
            role_names = list(
                MembershipRole.objects.filter(membership=membership).values_list(
                    "role__name", flat=True
                )
            )
            result.append(_membership_dict(membership, role_names))
    return result


def _get_membership_in_org(organisation_id, membership_id):
    membership = (
        Membership.objects.filter(organisation_id=organisation_id, pk=membership_id)
        .select_related("user", "organisation")
        .first()
    )
    if membership is None:
        raise ValidationError({"detail": "Membership not found in this organisation."})
    return membership


def assign_role(user, organisation_id, membership_id, role_id):
    _actor, actor_perms = require_permission(user, organisation_id, "member.assign_role")
    with tenant_context(organisation_id, user.pk, user.email):
        target = _get_membership_in_org(organisation_id, membership_id)
        role = _get_role_in_org(organisation_id, role_id)
        role_perms = set(role.permissions.values_list("permission", flat=True))
        if not role_perms.issubset(actor_perms):
            raise PermissionDenied("You cannot assign a role with permissions you do not hold.")
        MembershipRole.objects.get_or_create(
            organisation_id=organisation_id, membership=target, role=role
        )
        record_audit(
            "role.assigned",
            actor=user,
            organisation_id=organisation_id,
            target_type="membership",
            target_id=str(target.pk),
            metadata={"role_id": str(role.pk)},
        )


def remove_role_assignment(user, organisation_id, membership_id, role_id):
    require_permission(user, organisation_id, "member.assign_role")
    with tenant_context(organisation_id, user.pk, user.email):
        target = _get_membership_in_org(organisation_id, membership_id)
        role = _get_role_in_org(organisation_id, role_id)
        if (
            role.is_owner_role
            and target.status == MembershipStatus.ACTIVE
            and _count_active_owners(organisation_id) <= 1
        ):
            raise ValidationError({"detail": "The last active owner cannot be demoted."})
        MembershipRole.objects.filter(
            organisation_id=organisation_id, membership=target, role=role
        ).delete()
        record_audit(
            "role.removed",
            actor=user,
            organisation_id=organisation_id,
            target_type="membership",
            target_id=str(target.pk),
            metadata={"role_id": str(role.pk)},
        )


def set_member_status(user, organisation_id, membership_id, new_status, action):
    require_permission(user, organisation_id, "member.revoke")
    with tenant_context(organisation_id, user.pk, user.email):
        target = _get_membership_in_org(organisation_id, membership_id)
        if target.user_id == user.pk and new_status != MembershipStatus.ACTIVE:
            raise ValidationError({"detail": "You cannot suspend or revoke your own membership."})
        if new_status != MembershipStatus.ACTIVE and target.status == MembershipStatus.ACTIVE:
            has_owner = MembershipRole.objects.filter(
                membership=target, role__system_key="owner"
            ).exists()
            if has_owner and _count_active_owners(organisation_id) <= 1:
                raise ValidationError({"detail": "The last active owner cannot be removed."})
        target.status = new_status
        target.save(update_fields=["status", "updated_at"])
        record_audit(
            action,
            actor=user,
            organisation_id=organisation_id,
            target_type="membership",
            target_id=str(target.pk),
        )
    return _membership_dict(target)


def create_invitation(actor, organisation_id, email, role_id=None):
    _membership, actor_perms = require_permission(actor, organisation_id, "member.invite")
    email = normalize_email_address(email)
    with tenant_context(organisation_id, actor.pk, actor.email):
        role = None
        if role_id is not None:
            role = _get_role_in_org(organisation_id, role_id)
            if role.is_owner_role:
                raise ValidationError(
                    {"detail": "The Owner role cannot be assigned by invitation."}
                )
            if role.system_key != "general_member" and "member.assign_role" not in actor_perms:
                raise PermissionDenied(
                    "You need the assign-role permission to invite with a specific role."
                )
            role_perms = set(role.permissions.values_list("permission", flat=True))
            if "member.assign_role" in actor_perms and not role_perms.issubset(actor_perms):
                raise PermissionDenied(
                    "You cannot invite with a role holding permissions you do not hold."
                )
        org = Organisation.objects.get(pk=organisation_id)
        invitation, raw = Invitation.create_for_org(org, email, actor, role=role)
        record_audit(
            "member.invited",
            actor=actor,
            organisation=org,
            target_type="invitation",
            target_id=str(invitation.pk),
            metadata={"email": email},
        )
        result = {
            "id": str(invitation.pk),
            "email": invitation.email,
            "role_id": str(role.pk) if role else None,
            "expires_at": invitation.expires_at.isoformat(),
            "status": invitation.status,
        }
        send_mail(
            "You are invited to join an AgriFlow organisation",
            f"Accept your AgriFlow invitation using this token (valid 72 hours):\n\n{raw}\n\n"
            f"{settings.FRONTEND_BASE_URL}",
            settings.DEFAULT_FROM_EMAIL,
            [email],
            fail_silently=True,
        )
    return result


def accept_invitation(user, raw_token):
    token_hash = hash_token(raw_token or "")
    # NOTE: do not select_related("organisation") here - under RLS the
    # organisation row is invisible until tenant context is established
    # (the invitee is not a member yet), and the inner join would drop
    # the invitation row. Fetch ids only, then re-fetch in tenant context.
    with user_context(user.pk, user.email):
        invitation = (
            Invitation.objects.only("id", "organisation_id", "email", "status", "expires_at")
            .filter(token_hash=token_hash, status=InvitationStatus.PENDING)
            .first()
        )
    if invitation is None:
        raise ValidationError({"detail": "Invalid or expired invitation."})
    if invitation.email != user.email:
        raise PermissionDenied("This invitation was sent to a different email address.")
    with tenant_context(invitation.organisation_id, user.pk, user.email):
        org = Organisation.objects.get(pk=invitation.organisation_id)
        current = Invitation.objects.get(pk=invitation.pk)
        now = timezone.now()
        if current.status != InvitationStatus.PENDING or current.expires_at <= now:
            raise ValidationError({"detail": "Invalid or expired invitation."})
        if org.status != OrganisationStatus.ACTIVE:
            raise PermissionDenied("This organisation is not active.")
        membership, _created = Membership.objects.get_or_create(
            organisation=org, user=user, defaults={"status": MembershipStatus.ACTIVE}
        )
        if membership.status != MembershipStatus.ACTIVE:
            membership.status = MembershipStatus.ACTIVE
            membership.save(update_fields=["status", "updated_at"])
        role = current.role
        if role is None:
            role = Role.objects.get(organisation=org, system_key="general_member")
        MembershipRole.objects.get_or_create(organisation=org, membership=membership, role=role)
        current.status = InvitationStatus.ACCEPTED
        current.consumed_at = now
        current.accepted_membership = membership
        current.save(update_fields=["status", "consumed_at", "accepted_membership", "updated_at"])
        record_audit(
            "member.accepted",
            actor=user,
            organisation=org,
            target_type="membership",
            target_id=str(membership.pk),
        )
        result = _membership_dict(membership, [role.name])
    return result


def list_audit_events(user, organisation_id):
    require_permission(user, organisation_id, "audit.view")
    from core.models import AuditEvent

    with tenant_context(organisation_id, user.pk, user.email):
        events = (
            AuditEvent.objects.filter(organisation_id=organisation_id)
            .select_related("actor")
            .order_by("-created_at")[:100]
        )
        result = [
            {
                "id": str(e.pk),
                "action": e.action,
                "actor_id": str(e.actor_id) if e.actor_id else None,
                "target_type": e.target_type,
                "target_id": e.target_id,
                "metadata": e.metadata,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ]
    return result


def list_user_organisations(user):
    with user_context(user.pk, user.email):
        memberships = list(
            Membership.objects.select_related("organisation")
            .exclude(status=MembershipStatus.REMOVED)
            .filter(user=user)
            .order_by("joined_at")
        )
    result = []
    for membership in memberships:
        org = membership.organisation
        with tenant_context(org.pk, user.pk, user.email):
            role_names = list(
                MembershipRole.objects.filter(membership=membership).values_list(
                    "role__name", flat=True
                )
            )
        entry = _org_dict(org)
        entry.update(
            {
                "membership_id": str(membership.pk),
                "membership_status": membership.status,
                "roles": role_names,
            }
        )
        result.append(entry)
    return result


def switch_organisation(user, organisation_id):
    membership = get_active_membership(user, organisation_id)
    org = membership.organisation
    if org.status != OrganisationStatus.ACTIVE:
        raise PermissionDenied("This organisation is not active.")
    with tenant_context(org.pk, user.pk, user.email):
        record_audit(
            "organisation.switched",
            actor=user,
            organisation=org,
            target_type="organisation",
            target_id=str(org.pk),
        )
    return _org_dict(org)


def get_organisation(user, organisation_id):
    membership = get_active_membership(user, organisation_id)
    return _org_dict(membership.organisation)


def update_organisation(user, organisation_id, data):
    membership, _perms = require_permission(user, organisation_id, "org.update")
    org = membership.organisation
    with tenant_context(org.pk, user.pk, user.email):
        if "name" in data:
            org.name = data["name"]
        if "organisation_type" in data:
            org.organisation_type = data["organisation_type"]
        org.save(update_fields=["name", "organisation_type", "updated_at"])
        record_audit(
            "organisation.updated",
            actor=user,
            organisation=org,
            target_type="organisation",
            target_id=str(org.pk),
            metadata={"fields": sorted(data.keys())},
        )
    return _org_dict(org)


def set_organisation_status(user, organisation_id, new_status):
    membership, _perms = require_permission(
        user, organisation_id, "org.suspend", allow_suspended_org=True
    )
    org = membership.organisation
    allowed = {
        OrganisationStatus.ACTIVE: {OrganisationStatus.SUSPENDED, OrganisationStatus.CLOSED},
        OrganisationStatus.SUSPENDED: {OrganisationStatus.ACTIVE, OrganisationStatus.CLOSED},
        OrganisationStatus.CLOSED: set(),
    }
    if new_status not in allowed[org.status]:
        raise ValidationError({"detail": "Organisation status transition is not allowed."})
    with tenant_context(org.pk, user.pk, user.email):
        org.status = new_status
        org.save(update_fields=["status", "updated_at"])
        record_audit(
            f"organisation.{new_status}",
            actor=user,
            organisation=org,
            target_type="organisation",
            target_id=str(org.pk),
        )
    return _org_dict(org)
