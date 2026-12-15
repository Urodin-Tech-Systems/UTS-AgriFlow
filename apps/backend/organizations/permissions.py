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
    "catalogue.view": "View the global commodity catalogue",
    "producer.view": "View producer and supplier profiles",
    "producer.manage": "Create and manage producer and supplier profiles",
    "production.view": "View production records",
    "production.manage": "Create and manage production records",
}

ALL_PERMISSIONS = sorted(PERMISSIONS)

# system_key -> (display name, permissions)
SYSTEM_ROLES = {
    "owner": ("Owner", ALL_PERMISSIONS),
    "administrator": (
        "Administrator",
        [p for p in ALL_PERMISSIONS if p != "org.suspend"],
    ),
    "manager": (
        "Manager",
        [
            "member.list",
            "member.invite",
            "audit.view",
            "catalogue.view",
            "producer.view",
            "production.view",
        ],
    ),
    "procurement_officer": (
        "Procurement Officer",
        ["member.list", "catalogue.view", "producer.view"],
    ),
    "field_agent": (
        "Field Agent",
        [
            "member.list",
            "catalogue.view",
            "producer.view",
            "producer.manage",
            "production.view",
            "production.manage",
        ],
    ),
    "warehouse_officer": ("Warehouse Officer", ["member.list", "catalogue.view"]),
    "finance_officer": ("Finance Officer", ["audit.view"]),
    "logistics_officer": ("Logistics Officer", ["member.list"]),
    "analyst": (
        "Analyst",
        ["audit.view", "member.list", "catalogue.view", "producer.view", "production.view"],
    ),
    "general_member": (
        "General Member",
        ["member.list", "catalogue.view", "producer.view", "production.view"],
    ),
}

DEFAULT_INVITATION_ROLE = "general_member"
