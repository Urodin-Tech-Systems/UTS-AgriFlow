"""Organisation services: all business rules and tenant-context boundaries.

Views stay thin; every organisation-scoped operation verifies active
membership (and permission where required) here, then runs inside
``tenant_context`` so PostgreSQL RLS enforces the same boundary.
"""

import uuid
from urllib.parse import urlencode

from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from core.audit import record_audit
from core.tenancy import tenant_context, user_context
from core.tokens import hash_token
from identity.email import enqueue_email
from identity.email_templates import transactional_message
from identity.models import normalize_email_address
from organizations.models import (
    EmailDomain,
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
        invitation_query = urlencode({"token": raw, "email": email})
        invitation_url = (
            f"{settings.FRONTEND_BASE_URL.rstrip('/')}/accept-invitation?{invitation_query}"
        )
        text, html = transactional_message(
            heading="You are invited to AgriFlow",
            intro=f"You have been invited to join {org.name}.",
            action_url=invitation_url,
            action_label="Review invitation",
            expiry="This invitation expires in 72 hours.",
            footer="If you were not expecting this invitation, you can ignore this message.",
        )
        enqueue_email(
            recipient=email,
            subject=f"Invitation to join {org.name} on AgriFlow",
            text_body=f"{text}\n\n{raw}",
            html_body=html,
            category="invitation",
            dedupe_key=f"invitation:{invitation.pk}",
        )
    return result


def accept_invitation(user, raw_token):
    if not user.is_verified:
        raise PermissionDenied(
            "Verify your email address before accepting an organisation invitation."
        )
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
        # The invitation row is a single-use capability. Lock it before
        # checking status or creating membership so concurrent accept/revoke
        # requests cannot both consume the same invitation.
        current = Invitation.objects.select_for_update().get(pk=invitation.pk)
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


def _normalise_domain(value):
    import re

    raw = (value or "").strip().rstrip(".").lower()
    if not raw or "@" in raw or "/" in raw or " " in raw:
        raise ValidationError({"domain": ["Enter a valid DNS domain name."]})
    try:
        domain = raw.encode("idna").decode("ascii")
    except UnicodeError:
        raise ValidationError({"domain": ["Enter a valid DNS domain name."]}) from None
    if (
        len(domain) > 253
        or "." not in domain
        or not re.fullmatch(
            r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", domain
        )
    ):
        raise ValidationError({"domain": ["Enter a valid fully-qualified domain name."]})
    return domain


def list_email_domains(user, organisation_id):
    require_permission(user, organisation_id, "org.update")
    with tenant_context(organisation_id, user.pk, user.email):
        return [
            {
                "id": str(row.pk),
                "domain": row.domain,
                "verified": row.verified_at is not None,
                "verified_at": row.verified_at.isoformat() if row.verified_at else None,
                "challenge_expires_at": row.challenge_expires_at.isoformat()
                if row.challenge_expires_at
                else None,
            }
            for row in EmailDomain.objects.filter(organisation_id=organisation_id)
        ]


def verify_domain(user, organisation_id, domain):
    import secrets
    from datetime import timedelta

    from django.db import IntegrityError

    require_permission(user, organisation_id, "org.update")
    domain = _normalise_domain(domain)
    raw_token = secrets.token_urlsafe(32)
    with tenant_context(organisation_id, user.pk, user.email):
        try:
            row, _created = EmailDomain.objects.get_or_create(
                organisation_id=organisation_id,
                domain=domain,
            )
        except IntegrityError:
            raise ValidationError(
                {"domain": ["This domain is already registered to another organisation."]}
            ) from None
        if row.organisation_id != organisation_id:
            raise ValidationError(
                {"domain": ["This domain is already registered to another organisation."]}
            )
        if row.verified_at:
            return {
                "id": str(row.pk),
                "domain": row.domain,
                "verified": True,
                "verified_at": row.verified_at.isoformat(),
            }
        row.challenge_token_hash = hash_token(raw_token)
        row.challenge_expires_at = timezone.now() + timedelta(hours=48)
        row.save(
            update_fields=[
                "challenge_token_hash",
                "challenge_expires_at",
                "updated_at",
            ]
        )
        record_audit(
            "organisation.email_domain_verification_started",
            actor=user,
            organisation_id=organisation_id,
            target_type="email_domain",
            target_id=str(row.pk),
            metadata={"domain": domain, "method": "dns_txt"},
        )
        return {
            "id": str(row.pk),
            "domain": domain,
            "verified": row.verified_at is not None,
            "record_type": "TXT",
            "record_name": f"_agriflow-verification.{domain}",
            "record_value": f"agriflow-verification={raw_token}",
            "expires_at": row.challenge_expires_at.isoformat(),
        }


def complete_domain_verification(user, organisation_id, domain_id):
    import dns.resolver
    from dns.exception import DNSException

    require_permission(user, organisation_id, "org.update")
    with tenant_context(organisation_id, user.pk, user.email):
        row = (
            EmailDomain.objects.select_for_update()
            .filter(organisation_id=organisation_id, pk=domain_id)
            .first()
        )
        if row is None:
            raise ValidationError({"detail": "Email domain not found."})
        if row.verified_at:
            return {"id": str(row.pk), "domain": row.domain, "verified": True}
        if (
            not row.challenge_token_hash
            or not row.challenge_expires_at
            or row.challenge_expires_at <= timezone.now()
        ):
            raise ValidationError(
                {"detail": "The DNS verification challenge has expired. Generate a new challenge."}
            )
        record_name = f"_agriflow-verification.{row.domain}"
        try:
            answers = dns.resolver.resolve(record_name, "TXT", lifetime=5)
            values = {
                b"".join(
                    part if isinstance(part, bytes) else str(part).encode("utf-8")
                    for part in answer.strings
                ).decode("utf-8")
                for answer in answers
            }
        except DNSException:
            raise ValidationError(
                {"detail": "The DNS TXT record could not be found. Check the record and try again."}
            ) from None
        except (OSError, TimeoutError):
            raise ValidationError(
                {"detail": "DNS verification is temporarily unavailable. Try again."}
            ) from None
        expected_prefix = "agriflow-verification="
        matched = any(
            value.startswith(expected_prefix)
            and hash_token(value[len(expected_prefix) :]) == row.challenge_token_hash
            for value in values
        )
        if not matched:
            raise ValidationError(
                {"detail": "The DNS TXT record does not match this verification challenge."}
            )
        row.verified_at = timezone.now()
        row.challenge_token_hash = ""
        row.challenge_expires_at = None
        row.verification_method = "dns_txt"
        row.verified_by = user
        row.save(
            update_fields=[
                "verified_at",
                "challenge_token_hash",
                "challenge_expires_at",
                "verification_method",
                "verified_by",
                "updated_at",
            ]
        )
        record_audit(
            "organisation.email_domain_verified",
            actor=user,
            organisation_id=organisation_id,
            target_type="email_domain",
            target_id=str(row.pk),
            metadata={"domain": row.domain, "method": "dns_txt"},
        )
        return {
            "id": str(row.pk),
            "domain": row.domain,
            "verified": True,
            "verified_at": row.verified_at.isoformat(),
        }


def validate_invitation_for_email(email, raw_token):
    email = normalize_email_address(email)
    if not raw_token:
        return None
    with user_context(None, email):
        invitation = (
            Invitation.objects.filter(
                token_hash=hash_token(raw_token), email=email, status=InvitationStatus.PENDING
            )
            .only("id", "expires_at", "email")
            .first()
        )
    if invitation is None or invitation.expires_at <= timezone.now():
        raise ValidationError({"invitation_token": ["This invitation is invalid or has expired."]})
    return invitation


def inspect_invitation(email, raw_token):
    email = normalize_email_address(email)
    with user_context(None, email):
        invitation = (
            Invitation.objects.filter(
                token_hash=hash_token(raw_token or ""), email=email, status=InvitationStatus.PENDING
            )
            .only("id", "organisation_id", "email", "status", "expires_at")
            .first()
        )
    if invitation is None or invitation.expires_at <= timezone.now():
        raise ValidationError({"detail": "This invitation is invalid or has expired."})
    with tenant_context(invitation.organisation_id, None, email):
        organisation = Organisation.objects.get(pk=invitation.organisation_id)
        return {
            "email": invitation.email,
            "organisation": _org_dict(organisation),
            "expires_at": invitation.expires_at.isoformat(),
        }


def list_invitations(user, organisation_id):
    require_permission(user, organisation_id, "member.invite")
    now = timezone.now()
    with tenant_context(organisation_id, user.pk, user.email):
        rows = list(
            Invitation.objects.filter(organisation_id=organisation_id).select_related(
                "role", "invited_by"
            )
        )
        result = []
        for row in rows:
            if row.status == InvitationStatus.PENDING and row.expires_at <= now:
                row.status = InvitationStatus.EXPIRED
                row.save(update_fields=["status", "updated_at"])
            result.append(
                {
                    "id": str(row.pk),
                    "email": row.email,
                    "status": row.status,
                    "role_id": str(row.role_id) if row.role_id else None,
                    "invited_by": str(row.invited_by_id) if row.invited_by_id else None,
                    "expires_at": row.expires_at.isoformat(),
                    "created_at": row.created_at.isoformat(),
                }
            )
        return result


def revoke_invitation(user, organisation_id, invitation_id):
    require_permission(user, organisation_id, "member.invite")
    with tenant_context(organisation_id, user.pk, user.email):
        row = (
            Invitation.objects.select_for_update()
            .filter(organisation_id=organisation_id, pk=invitation_id)
            .first()
        )
        if row is None:
            raise ValidationError({"detail": "Invitation not found."})
        if row.status != InvitationStatus.PENDING:
            raise ValidationError({"detail": "Only pending invitations can be revoked."})
        row.status = InvitationStatus.REVOKED
        row.save(update_fields=["status", "updated_at"])
        record_audit(
            "member.invitation_revoked",
            actor=user,
            organisation_id=organisation_id,
            target_type="invitation",
            target_id=str(row.pk),
            metadata={"email": row.email},
        )
        return {"id": str(row.pk), "status": row.status}
