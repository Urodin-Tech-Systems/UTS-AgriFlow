"""Organisation permission catalogue and predefined role templates."""

PERMISSIONS = {
    "org.update": "Update organisation profile and settings",
    "org.suspend": "Suspend or reactivate the organisation",
    "member.list": "List organisation members",
    "member.invite": "Invite members",
    "member.revoke": "Revoke, suspend or reactivate memberships",
    "member.assign_role": "Assign roles to members",
    "role.manage": "Create and manage custom roles",
    "audit.view": "View organisation audit events",
}

ALL_PERMISSIONS = sorted(PERMISSIONS)

# system_key -> (display name, permissions)
SYSTEM_ROLES = {
    "owner": ("Owner", ALL_PERMISSIONS),
    "administrator": (
        "Administrator",
        [p for p in ALL_PERMISSIONS if p != "org.suspend"],
    ),
    "manager": ("Manager", ["member.list", "member.invite", "audit.view"]),
    "procurement_officer": ("Procurement Officer", ["member.list"]),
    "field_agent": ("Field Agent", ["member.list"]),
    "warehouse_officer": ("Warehouse Officer", ["member.list"]),
    "finance_officer": ("Finance Officer", ["audit.view"]),
    "logistics_officer": ("Logistics Officer", ["member.list"]),
    "analyst": ("Analyst", ["audit.view", "member.list"]),
    "general_member": ("General Member", ["member.list"]),
}

DEFAULT_INVITATION_ROLE = "general_member"
